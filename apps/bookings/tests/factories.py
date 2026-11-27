from datetime import date, timedelta
from decimal import Decimal

from django.utils import timezone

from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking


def days(n: int) -> date:
    """Date n days from today (negative = in the past)."""
    return timezone.localdate() + timedelta(days=n)


def make_booking(listing, tenant, check_in: date, check_out: date, status=BookingStatus.PENDING) -> Booking:
    """Creates a booking directly in the DB, bypassing business rules (e.g. for past stays)."""
    nights = (check_out - check_in).days
    return Booking.objects.create(
        listing=listing, tenant=tenant, check_in=check_in, check_out=check_out,
        price_per_night=listing.price, total_price=listing.price * nights, status=status,
    )
