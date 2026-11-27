from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.bookings.tests.factories import days, make_booking
from apps.listings.tests.factories import make_listing, make_user


class BookingTestCase(APITestCase):
    def setUp(self):
        self.landlord = make_user('landlord@example.com', 'landlord')
        self.other_landlord = make_user('other@example.com', 'landlord')
        self.tenant = make_user('tenant@example.com', 'tenant')
        self.other_tenant = make_user('tenant2@example.com', 'tenant')
        self.listing = make_listing(self.landlord, price=Decimal('80.00'))

    def book(self, check_in, check_out, user=None, listing=None):
        self.client.force_authenticate(user or self.tenant)
        return self.client.post(reverse('booking-list'), {
            'listing_id': (listing or self.listing).id,
            'check_in': check_in.isoformat(),
            'check_out': check_out.isoformat(),
        })

    def action(self, name, booking, user):
        self.client.force_authenticate(user)
        return self.client.post(reverse(f'booking-{name}', args=[booking.id]))


class CreateBookingTests(BookingTestCase):
    def test_tenant_books_listing(self):
        response = self.book(days(5), days(8))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data['status'], BookingStatus.PENDING)
        self.assertEqual(response.data['nights'], 3)
        self.assertEqual(response.data['total_price'], '240.00')

    def test_price_is_copied_at_booking_time(self):
        self.book(days(5), days(8))
        self.listing.price = Decimal('200.00')
        self.listing.save()
        self.assertEqual(Booking.objects.get().total_price, Decimal('240.00'))

    def test_landlord_cannot_book(self):
        response = self.book(days(5), days(8), user=self.other_landlord)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_check_out_before_check_in_returns_400(self):
        response = self.book(days(8), days(5))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('check_out', response.data['error']['details'])

    def test_past_check_in_returns_400(self):
        response = self.book(days(-1), days(3))
        self.assertEqual(response.data['error']['code'], 'invalid_booking_dates')

    def test_inactive_or_missing_listing_returns_404(self):
        self.listing.is_active = False
        self.listing.save()
        self.assertEqual(self.book(days(5), days(8)).status_code, status.HTTP_404_NOT_FOUND)
        self.client.force_authenticate(self.tenant)
        response = self.client.post(reverse('booking-list'), {
            'listing_id': 99999, 'check_in': days(5).isoformat(), 'check_out': days(8).isoformat(),
        })
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class OverlapTests(BookingTestCase):
    def setUp(self):
        super().setUp()
        # existing stay: nights of days 10..14, check-out on day 15
        self.existing = make_booking(self.listing, self.other_tenant, days(10), days(15))

    def assert_conflict(self, check_in, check_out):
        response = self.book(check_in, check_out)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT, (check_in, check_out))
        self.assertEqual(response.data['error']['code'], 'dates_unavailable')

    def assert_free(self, check_in, check_out):
        response = self.book(check_in, check_out)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, (check_in, check_out, response.data))
        Booking.objects.filter(pk=response.data['id']).delete()

    def test_overlapping_ranges_conflict(self):
        self.assert_conflict(days(8), days(11))    # ends inside
        self.assert_conflict(days(12), days(20))   # starts inside
        self.assert_conflict(days(11), days(13))   # fully inside
        self.assert_conflict(days(5), days(20))    # covers whole range
        self.assert_conflict(days(10), days(15))   # exactly the same

    def test_check_out_day_is_free_for_next_guest(self):
        self.assert_free(days(15), days(18))       # check-in on previous check-out day
        self.assert_free(days(7), days(10))        # check-out on next check-in day

    def test_cancelled_and_rejected_bookings_do_not_block(self):
        for final_status in (BookingStatus.CANCELLED, BookingStatus.REJECTED):
            self.existing.status = final_status
            self.existing.save()
            self.assert_free(days(10), days(15))

    def test_confirmed_booking_blocks(self):
        self.existing.status = BookingStatus.CONFIRMED
        self.existing.save()
        self.assert_conflict(days(12), days(13))

    def test_other_listing_is_not_affected(self):
        other_listing = make_listing(self.landlord, title='Another flat in Berlin')
        response = self.book(days(10), days(15), listing=other_listing)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class StatusChangeTests(BookingTestCase):
    def setUp(self):
        super().setUp()
        self.booking = make_booking(self.listing, self.tenant, days(10), days(12))

    def test_owner_confirms(self):
        response = self.action('confirm', self.booking, self.landlord)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], BookingStatus.CONFIRMED)

    def test_owner_rejects(self):
        response = self.action('reject', self.booking, self.landlord)
        self.assertEqual(response.data['status'], BookingStatus.REJECTED)

    def test_other_landlord_cannot_confirm(self):
        response = self.action('confirm', self.booking, self.other_landlord)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_tenant_cannot_confirm(self):
        response = self.action('confirm', self.booking, self.tenant)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_cannot_confirm_twice_or_after_reject(self):
        self.action('reject', self.booking, self.landlord)
        response = self.action('confirm', self.booking, self.landlord)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data['error']['code'], 'invalid_status_transition')

    def test_cannot_confirm_after_check_in_passed(self):
        old = make_booking(self.listing, self.tenant, days(-3), days(-1))
        response = self.action('confirm', old, self.landlord)
        self.assertEqual(response.data['error']['code'], 'booking_expired')

    def test_tenant_cancels_pending(self):
        response = self.action('cancel', self.booking, self.tenant)
        self.assertEqual(response.data['status'], BookingStatus.CANCELLED)

    def test_tenant_cancels_confirmed_before_deadline(self):
        self.booking.status = BookingStatus.CONFIRMED
        self.booking.save()
        self.assertEqual(self.action('cancel', self.booking, self.tenant).status_code, status.HTTP_200_OK)

    def test_confirmed_cannot_be_cancelled_after_deadline(self):
        soon = make_booking(self.listing, self.tenant, days(1), days(3), status=BookingStatus.CONFIRMED)
        response = self.action('cancel', soon, self.tenant)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data['error']['code'], 'cancellation_deadline_passed')

    def test_other_tenant_cannot_cancel(self):
        response = self.action('cancel', self.booking, self.other_tenant)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_cannot_cancel_twice(self):
        self.action('cancel', self.booking, self.tenant)
        response = self.action('cancel', self.booking, self.tenant)
        self.assertEqual(response.data['error']['code'], 'invalid_status_transition')


class ListBookingTests(BookingTestCase):
    def setUp(self):
        super().setUp()
        self.active = make_booking(self.listing, self.tenant, days(10), days(12))
        self.completed = make_booking(self.listing, self.tenant, days(-10), days(-7), status=BookingStatus.CONFIRMED)
        self.cancelled = make_booking(self.listing, self.tenant, days(20), days(22), status=BookingStatus.CANCELLED)
        self.foreign = make_booking(self.listing, self.other_tenant, days(30), days(32))

    def ids(self, url, user, **params):
        self.client.force_authenticate(user)
        response = self.client.get(url, params)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        return {item['id'] for item in response.data['results']}

    def test_tenant_sees_only_own_bookings(self):
        self.assertEqual(self.ids(reverse('booking-list'), self.tenant),
                         {self.active.id, self.completed.id, self.cancelled.id})

    def test_scopes(self):
        url = reverse('booking-list')
        self.assertEqual(self.ids(url, self.tenant, scope='active'), {self.active.id})
        self.assertEqual(self.ids(url, self.tenant, scope='completed'), {self.completed.id})
        self.assertEqual(self.ids(url, self.tenant, scope='cancelled'), {self.cancelled.id})

    def test_completed_flag(self):
        self.client.force_authenticate(self.tenant)
        response = self.client.get(reverse('booking-detail', args=[self.completed.id]))
        self.assertTrue(response.data['is_completed'])

    def test_landlord_sees_requests_for_own_listings(self):
        url = reverse('booking-requests')
        self.assertEqual(self.ids(url, self.landlord, status='pending'), {self.active.id, self.foreign.id})
        self.assertEqual(self.ids(url, self.other_landlord), set())

    def test_detail_visible_to_tenant_and_owner_only(self):
        url = reverse('booking-detail', args=[self.active.id])
        for user, expected in ((self.tenant, 200), (self.landlord, 200),
                               (self.other_tenant, 404), (self.other_landlord, 404)):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(url).status_code, expected, user.email)

    def test_invalid_scope_returns_400(self):
        self.client.force_authenticate(self.tenant)
        response = self.client.get(reverse('booking-list'), {'scope': 'future'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
