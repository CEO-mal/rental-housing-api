from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.listings.models import Listing
from apps.listings.tests.factories import make_listing, make_user

VALID_PAYLOAD = {
    'title': 'Cozy studio in Mitte',
    'description': 'Fully furnished, fast Wi-Fi.',
    'city': 'Berlin',
    'district': 'Mitte',
    'postal_code': '10115',
    'price': '65.50',
    'rooms': '1.5',
    'property_type': 'studio',
}


class ListingCreateTests(APITestCase):
    url = reverse('listing-list')

    def setUp(self):
        self.landlord = make_user('landlord@example.com', 'landlord')
        self.tenant = make_user('tenant@example.com', 'tenant')

    def test_landlord_creates_listing(self):
        self.client.force_authenticate(self.landlord)
        response = self.client.post(self.url, VALID_PAYLOAD)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['owner']['id'], self.landlord.id)
        self.assertTrue(response.data['is_active'])
        self.assertEqual(response.data['rooms'], '1.5')

    def test_tenant_cannot_create(self):
        self.client.force_authenticate(self.tenant)
        response = self.client.post(self.url, VALID_PAYLOAD)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data['error']['code'], 'permission_denied')

    def test_anonymous_cannot_create(self):
        response = self.client.post(self.url, VALID_PAYLOAD)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_data_returns_400_with_details(self):
        self.client.force_authenticate(self.landlord)
        payload = {**VALID_PAYLOAD, 'price': '0', 'postal_code': '123', 'property_type': 'castle', 'title': 'abc'}
        response = self.client.post(self.url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        details = response.data['error']['details']
        for field in ('price', 'postal_code', 'property_type', 'title'):
            self.assertIn(field, details)

    def test_owner_cannot_be_set_from_payload(self):
        other = make_user('other@example.com', 'landlord')
        self.client.force_authenticate(self.landlord)
        response = self.client.post(self.url, {**VALID_PAYLOAD, 'owner': other.id})
        self.assertEqual(response.data['owner']['id'], self.landlord.id)


class ListingManageTests(APITestCase):
    def setUp(self):
        self.owner = make_user('owner@example.com', 'landlord')
        self.other_landlord = make_user('other@example.com', 'landlord')
        self.tenant = make_user('tenant@example.com', 'tenant')
        self.listing = make_listing(self.owner)
        self.detail_url = reverse('listing-detail', args=[self.listing.id])
        self.status_url = reverse('listing-status', args=[self.listing.id])

    def test_owner_updates_partially(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(self.detail_url, {'price': '99.00'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['price'], '99.00')
        self.assertEqual(response.data['title'], self.listing.title)

    def test_put_requires_all_fields(self):
        self.client.force_authenticate(self.owner)
        response = self.client.put(self.detail_url, {'price': '99.00'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_landlord_cannot_update(self):
        self.client.force_authenticate(self.other_landlord)
        response = self.client.patch(self.detail_url, {'price': '1.00'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data['error']['code'], 'not_listing_owner')

    def test_tenant_cannot_delete(self):
        self.client.force_authenticate(self.tenant)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Listing.objects.filter(pk=self.listing.id).exists())

    def test_owner_deletes(self):
        self.client.force_authenticate(self.owner)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Listing.objects.filter(pk=self.listing.id).exists())

    def test_missing_listing_returns_404(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(reverse('listing-detail', args=[99999]), {'price': '1.00'})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_deactivated_listing_hidden_from_others(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(self.status_url, {'is_active': False})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['is_active'])

        # owner still sees it
        self.assertEqual(self.client.get(self.detail_url).status_code, status.HTTP_200_OK)

        # others and anonymous do not
        self.client.force_authenticate(self.tenant)
        self.assertEqual(self.client.get(self.detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get(reverse('listing-list')).data['count'], 0)

    def test_reactivate(self):
        self.listing.is_active = False
        self.listing.save()
        self.client.force_authenticate(self.owner)
        response = self.client.patch(self.status_url, {'is_active': True})
        self.assertTrue(response.data['is_active'])

    def test_my_listings_include_inactive(self):
        make_listing(self.owner, title='Second flat, inactive', is_active=False)
        make_listing(self.other_landlord, title='Not mine at all')
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse('listing-my'))
        self.assertEqual(response.data['count'], 2)
