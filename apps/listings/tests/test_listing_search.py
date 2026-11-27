from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.listings.tests.factories import make_listing, make_user


class ListingSearchTests(APITestCase):
    url = reverse('listing-list')

    @classmethod
    def setUpTestData(cls):
        owner = make_user('owner@example.com', 'landlord')
        cls.cheap = make_listing(owner, title='Cheap room in Neukoelln', city='Berlin', district='Neukoelln',
                                 postal_code='12043', price=Decimal('30'), rooms=Decimal('1'),
                                 property_type='room')
        cls.mid = make_listing(owner, title='Family house with garden', description='Big garden and garage',
                               city='Munich', district='Schwabing', postal_code='80802',
                               price=Decimal('150'), rooms=Decimal('5'), property_type='house')
        cls.studio = make_listing(owner, title='Modern studio by the river', city='Hamburg',
                                  district='Altona', postal_code='22765', price=Decimal('70'),
                                  rooms=Decimal('1.5'), property_type='studio')
        make_listing(owner, title='Hidden inactive flat', city='Berlin', is_active=False)

    def ids(self, response):
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return [item['id'] for item in response.data['results']]

    def test_public_list_shows_only_active(self):
        response = self.client.get(self.url)
        self.assertEqual(response.data['count'], 3)

    def test_search_in_title_and_description(self):
        self.assertEqual(self.ids(self.client.get(self.url, {'search': 'garden'})), [self.mid.id])
        self.assertEqual(self.ids(self.client.get(self.url, {'search': 'GARAGE'})), [self.mid.id])

    def test_location_matches_city_district_postal_code(self):
        self.assertEqual(self.ids(self.client.get(self.url, {'location': 'munich'})), [self.mid.id])
        self.assertEqual(self.ids(self.client.get(self.url, {'location': 'Altona'})), [self.studio.id])
        self.assertEqual(self.ids(self.client.get(self.url, {'location': '120'})), [self.cheap.id])

    def test_price_range(self):
        ids = self.ids(self.client.get(self.url, {'price_min': 50, 'price_max': 100}))
        self.assertEqual(ids, [self.studio.id])

    def test_rooms_range(self):
        ids = self.ids(self.client.get(self.url, {'rooms_min': '1.5', 'ordering': 'price'}))
        self.assertEqual(ids, [self.studio.id, self.mid.id])

    def test_several_property_types(self):
        response = self.client.get(self.url + '?property_type=room&property_type=studio&ordering=price')
        self.assertEqual(self.ids(response), [self.cheap.id, self.studio.id])

    def test_combined_filters(self):
        ids = self.ids(self.client.get(self.url, {'location': 'berlin', 'price_max': 50, 'property_type': 'room'}))
        self.assertEqual(ids, [self.cheap.id])

    def test_ordering_by_price(self):
        self.assertEqual(self.ids(self.client.get(self.url, {'ordering': 'price'})),
                         [self.cheap.id, self.studio.id, self.mid.id])
        self.assertEqual(self.ids(self.client.get(self.url, {'ordering': '-price'})),
                         [self.mid.id, self.studio.id, self.cheap.id])

    def test_ordering_by_date(self):
        self.assertEqual(self.ids(self.client.get(self.url, {'ordering': '-created_at'}))[0], self.studio.id)
        self.assertEqual(self.ids(self.client.get(self.url, {'ordering': 'created_at'}))[0], self.cheap.id)

    def test_invalid_params_return_400(self):
        for params in ({'price_min': 100, 'price_max': 10}, {'ordering': 'owner__email'},
                       {'property_type': 'castle'}, {'price_min': 'abc'}):
            response = self.client.get(self.url, params)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, params)

    def test_pagination(self):
        response = self.client.get(self.url, {'page_size': 2, 'ordering': 'price'})
        self.assertEqual(response.data['count'], 3)
        self.assertEqual(len(response.data['results']), 2)
        self.assertIsNotNone(response.data['next'])
        page2 = self.client.get(self.url, {'page_size': 2, 'page': 2, 'ordering': 'price'})
        self.assertEqual(self.ids(page2), [self.mid.id])

    def test_page_out_of_range_returns_404(self):
        response = self.client.get(self.url, {'page': 99})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
