from datetime import timedelta

from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.analytics.models import SearchQuery
from apps.analytics.services import AnalyticsService
from apps.listings.tests.factories import make_user


class NormalizeKeywordTests(SimpleTestCase):
    def test_normalization(self):
        self.assertEqual(AnalyticsService.normalize_keyword('  Berlin   MITTE '), 'berlin mitte')

    def test_empty_or_too_short_is_ignored(self):
        for raw in (None, '', '   ', 'a'):
            self.assertIsNone(AnalyticsService.normalize_keyword(raw))


class SearchRecordingTests(APITestCase):
    url = reverse('listing-list')

    def setUp(self):
        self.user = make_user('user@example.com')

    def test_search_is_saved_for_user(self):
        self.client.force_authenticate(self.user)
        self.client.get(self.url, {'search': '  Balcony '})
        query = SearchQuery.objects.get()
        self.assertEqual(query.keyword, 'balcony')
        self.assertEqual(query.user, self.user)

    def test_anonymous_search_is_saved_without_user(self):
        self.client.get(self.url, {'search': 'garden'})
        self.assertIsNone(SearchQuery.objects.get().user)

    def test_no_keyword_no_record(self):
        self.client.get(self.url, {'location': 'Berlin'})
        self.client.get(self.url)
        self.assertFalse(SearchQuery.objects.exists())

    def test_next_pages_are_not_counted_again(self):
        self.client.get(self.url, {'search': 'garden', 'page': 2})
        self.assertFalse(SearchQuery.objects.exists())

    def test_invalid_search_is_not_saved(self):
        self.client.get(self.url, {'search': 'garden', 'price_min': 'abc'})
        self.assertFalse(SearchQuery.objects.exists())


class PopularSearchesTests(APITestCase):
    url = reverse('analytics-popular-searches')

    def setUp(self):
        for keyword, times in (('berlin', 3), ('balcony', 2), ('garden', 1)):
            for _ in range(times):
                SearchQuery.objects.create(keyword=keyword)
        old = SearchQuery.objects.create(keyword='old keyword')
        SearchQuery.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=60))

    def test_most_frequent_first(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([(r['keyword'], r['count']) for r in response.data],
                         [('berlin', 3), ('balcony', 2), ('garden', 1)])

    def test_limit_and_period(self):
        self.assertEqual(len(self.client.get(self.url, {'limit': 2}).data), 2)
        keywords = [r['keyword'] for r in self.client.get(self.url, {'days': 90}).data]
        self.assertIn('old keyword', keywords)

    def test_invalid_params_return_400(self):
        for params in ({'limit': 0}, {'limit': 1000}, {'days': 'week'}):
            self.assertEqual(self.client.get(self.url, params).status_code, status.HTTP_400_BAD_REQUEST, params)


class MySearchesTests(APITestCase):
    url = reverse('analytics-my-searches')

    def setUp(self):
        self.user = make_user('user@example.com')
        self.other = make_user('other@example.com')
        for keyword in ('berlin', 'garden', 'berlin'):
            SearchQuery.objects.create(user=self.user, keyword=keyword)
        SearchQuery.objects.create(user=self.other, keyword='munich')

    def test_requires_auth(self):
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_own_history_grouped_by_keyword(self):
        self.client.force_authenticate(self.user)
        data = self.client.get(self.url).data
        self.assertEqual({r['keyword']: r['count'] for r in data}, {'berlin': 2, 'garden': 1})
        self.assertEqual(data[0]['keyword'], 'berlin')  # searched most recently

    def test_clear_history(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.delete(self.url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(SearchQuery.objects.filter(user=self.user).exists())
        self.assertTrue(SearchQuery.objects.filter(user=self.other).exists())
