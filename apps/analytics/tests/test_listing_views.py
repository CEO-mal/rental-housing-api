from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.analytics.models import ListingView
from apps.bookings.choices import BookingStatus
from apps.bookings.tests.factories import days, make_booking
from apps.listings.tests.factories import make_listing, make_user
from apps.reviews.models import Review


class ViewRecordingTests(APITestCase):
    def setUp(self):
        self.owner = make_user('owner@example.com', 'landlord')
        self.tenant = make_user('tenant@example.com')
        self.listing = make_listing(self.owner)
        self.url = reverse('listing-detail', args=[self.listing.id])

    def test_each_detail_view_is_recorded(self):
        self.client.get(self.url)
        self.client.force_authenticate(self.tenant)
        self.client.get(self.url)
        views = ListingView.objects.filter(listing=self.listing)
        self.assertEqual(views.count(), 2)
        self.assertEqual({v.user_id for v in views}, {None, self.tenant.id})

    def test_owner_views_are_not_counted(self):
        self.client.force_authenticate(self.owner)
        self.client.get(self.url)
        self.assertFalse(ListingView.objects.exists())

    def test_list_and_hidden_listing_are_not_counted(self):
        self.client.get(reverse('listing-list'))
        self.listing.is_active = False
        self.listing.save()
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(ListingView.objects.exists())

    def test_counters_in_listing_response(self):
        for _ in range(3):
            self.client.get(self.url)
        response = self.client.get(self.url)
        self.assertEqual(response.data['views_count'], 3)  # counted before this view is recorded
        self.assertEqual(response.data['reviews_count'], 0)
        self.assertIsNone(response.data['average_rating'])


class PopularityOrderingTests(APITestCase):
    url = reverse('listing-list')

    def setUp(self):
        owner = make_user('owner@example.com', 'landlord')
        guest = make_user('guest@example.com')
        self.quiet = make_listing(owner, title='Quiet listing, no views')
        self.viewed = make_listing(owner, title='Most viewed listing')
        self.reviewed = make_listing(owner, title='Most reviewed listing')

        for _ in range(5):
            ListingView.objects.create(listing=self.viewed)
        ListingView.objects.create(listing=self.reviewed)

        for i in range(2):
            booking = make_booking(self.reviewed, guest, days(-20 + i * 5), days(-18 + i * 5),
                                   status=BookingStatus.CONFIRMED)
            Review.objects.create(listing=self.reviewed, author=guest, booking=booking, rating=4 + i, text='x' * 20)

    def ids(self, ordering):
        response = self.client.get(self.url, {'ordering': ordering})
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return [item['id'] for item in response.data['results']]

    def test_order_by_views(self):
        self.assertEqual(self.ids('-views_count')[:2], [self.viewed.id, self.reviewed.id])

    def test_order_by_reviews(self):
        self.assertEqual(self.ids('-reviews_count')[0], self.reviewed.id)

    def test_counters_are_not_multiplied_by_joins(self):
        item = next(i for i in self.client.get(self.url).data['results'] if i['id'] == self.reviewed.id)
        self.assertEqual(item['views_count'], 1)
        self.assertEqual(item['reviews_count'], 2)
        self.assertEqual(item['average_rating'], '4.50')


class PopularListingsTests(APITestCase):
    url = reverse('analytics-popular-listings')

    def setUp(self):
        owner = make_user('owner@example.com', 'landlord')
        self.hot = make_listing(owner, title='Hot listing this month')
        self.old_hit = make_listing(owner, title='Was popular long ago')
        self.hidden = make_listing(owner, title='Hidden but viewed', is_active=False)

        for _ in range(3):
            ListingView.objects.create(listing=self.hot)
        for _ in range(10):
            ListingView.objects.create(listing=self.hidden)
        long_ago = timezone.now() - timedelta(days=100)
        for _ in range(10):
            view = ListingView.objects.create(listing=self.old_hit)
            ListingView.objects.filter(pk=view.pk).update(viewed_at=long_ago)

    def test_recent_views_only_active_listings(self):
        data = self.client.get(self.url).data
        self.assertEqual([(i['id'], i['recent_views']) for i in data], [(self.hot.id, 3)])

    def test_longer_period(self):
        data = self.client.get(self.url, {'days': 365}).data
        self.assertEqual([i['id'] for i in data], [self.old_hit.id, self.hot.id])
