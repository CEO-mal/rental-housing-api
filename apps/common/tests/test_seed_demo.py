from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from apps.analytics.models import ListingView, SearchQuery
from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.common.management.commands.seed_demo import DEMO_DOMAIN, LISTINGS
from apps.listings.models import Listing
from apps.reviews.models import Review
from apps.users.models import User


def seed(*args) -> str:
    out = StringIO()
    call_command('seed_demo', *args, stdout=out)
    return out.getvalue()


class SeedDemoTests(TestCase):
    def test_creates_consistent_demo_data(self):
        seed()
        today = timezone.localdate()

        self.assertEqual(User.objects.filter(email__endswith=DEMO_DOMAIN).count(), 7)
        self.assertEqual(Listing.objects.count(), len(LISTINGS))
        self.assertTrue(Listing.objects.filter(is_active=False).exists())
        self.assertTrue(Booking.objects.exists())
        self.assertTrue(Review.objects.exists())
        self.assertTrue(ListingView.objects.exists())
        self.assertTrue(SearchQuery.objects.exists())

        # every review belongs to an ended confirmed stay of its author
        for review in Review.objects.select_related('booking'):
            self.assertEqual(review.booking.status, BookingStatus.CONFIRMED)
            self.assertLessEqual(review.booking.check_out, today)
            self.assertEqual(review.author_id, review.booking.tenant_id)

        # blocking bookings never overlap on the same listing
        blocking = Booking.objects.filter(status__in=(BookingStatus.PENDING, BookingStatus.CONFIRMED))
        for booking in blocking:
            overlaps = blocking.filter(
                listing=booking.listing, check_in__lt=booking.check_out, check_out__gt=booking.check_in,
            ).exclude(pk=booking.pk)
            self.assertFalse(overlaps.exists(), booking)

        # history dates are spread into the past
        self.assertGreater(len(set(SearchQuery.objects.values_list('created_at__date', flat=True))), 1)
        self.assertGreater(len(set(ListingView.objects.values_list('viewed_at__date', flat=True))), 1)

    def test_demo_user_can_log_in(self):
        seed('--password', 'Custom-Demo-Pass-1')
        response = self.client.post('/api/auth/login/', {
            'email': f'katrin@{DEMO_DOMAIN}', 'password': 'Custom-Demo-Pass-1',
        })
        self.assertEqual(response.status_code, 200)

    def test_second_run_without_reset_does_nothing(self):
        seed()
        counts = (Listing.objects.count(), Booking.objects.count())
        output = seed()
        self.assertIn('already exists', output)
        self.assertEqual((Listing.objects.count(), Booking.objects.count()), counts)

    def test_reset_recreates_same_data_and_keeps_real_users(self):
        real = User.objects.create_user(email='real@example.com', password='Real-Pass-2026', name='Real')
        seed()
        counts = (Booking.objects.count(), Review.objects.count(), ListingView.objects.count())
        seed('--reset')
        self.assertEqual((Booking.objects.count(), Review.objects.count(), ListingView.objects.count()), counts)
        self.assertTrue(User.objects.filter(pk=real.pk).exists())
