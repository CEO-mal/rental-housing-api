"""Unit tests for pure business rules of BookingService (no HTTP)."""

from datetime import date
from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.bookings.choices import BookingStatus
from apps.bookings.errors import BookingDatesError
from apps.bookings.services import BookingService

TODAY = date(2026, 6, 10)


class ValidateDatesTests(SimpleTestCase):
    def test_valid_range(self):
        BookingService.validate_dates(date(2026, 6, 10), date(2026, 6, 12), TODAY)

    def test_rejects_past_check_in(self):
        with self.assertRaises(BookingDatesError):
            BookingService.validate_dates(date(2026, 6, 9), date(2026, 6, 12), TODAY)

    def test_rejects_zero_nights(self):
        with self.assertRaises(BookingDatesError):
            BookingService.validate_dates(date(2026, 6, 12), date(2026, 6, 12), TODAY)

    def test_rejects_too_long_stay(self):
        with self.assertRaises(BookingDatesError):
            BookingService.validate_dates(date(2026, 6, 10), date(2026, 9, 9), TODAY)  # 91 nights

    def test_rejects_too_far_in_advance(self):
        with self.assertRaises(BookingDatesError):
            BookingService.validate_dates(date(2027, 6, 11), date(2027, 6, 12), TODAY)


class PriceTests(SimpleTestCase):
    def test_nights_and_total(self):
        from decimal import Decimal
        nights = BookingService.calculate_nights(date(2026, 6, 10), date(2026, 6, 13))
        self.assertEqual(nights, 3)
        self.assertEqual(BookingService.calculate_total(Decimal('65.50'), nights), Decimal('196.50'))


class CanCancelTests(SimpleTestCase):
    service = BookingService()

    def booking(self, status, check_in):
        return SimpleNamespace(status=status, check_in=check_in)

    def test_pending_can_be_cancelled_until_check_in(self):
        self.assertTrue(self.service.can_cancel(self.booking(BookingStatus.PENDING, date(2026, 6, 11)), TODAY))
        self.assertFalse(self.service.can_cancel(self.booking(BookingStatus.PENDING, TODAY), TODAY))

    def test_confirmed_respects_deadline(self):
        # deadline = check-in minus 2 days
        self.assertTrue(self.service.can_cancel(self.booking(BookingStatus.CONFIRMED, date(2026, 6, 12)), TODAY))
        self.assertFalse(self.service.can_cancel(self.booking(BookingStatus.CONFIRMED, date(2026, 6, 11)), TODAY))

    def test_final_statuses_cannot_be_cancelled(self):
        for status in (BookingStatus.REJECTED, BookingStatus.CANCELLED):
            self.assertFalse(self.service.can_cancel(self.booking(status, date(2026, 7, 1)), TODAY))
