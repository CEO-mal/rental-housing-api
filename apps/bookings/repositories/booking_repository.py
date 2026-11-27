"""Database queries for bookings. Receives already validated data, no business rules."""

from datetime import date
from decimal import Decimal

from django.db.models import Q, QuerySet

from apps.bookings.models import Booking
from apps.listings.models import Listing


class BookingRepository:
    @staticmethod
    def _base() -> QuerySet[Booking]:
        return Booking.objects.select_related('listing', 'listing__owner', 'tenant')

    def get_by_id(self, booking_id: int) -> Booking | None:
        return self._base().filter(pk=booking_id).first()

    def get_by_id_for_update(self, booking_id: int) -> Booking | None:
        """Locks the booking row until the end of the transaction."""
        return self._base().select_for_update(of=('self',)).filter(pk=booking_id).first()

    @staticmethod
    def get_listing_for_update(listing_id: int) -> Listing | None:
        """Locks the listing row: parallel bookings of the same listing wait for each other."""
        return Listing.objects.select_for_update().filter(pk=listing_id).first()

    @staticmethod
    def has_overlap(listing_id: int, check_in: date, check_out: date, statuses) -> bool:
        # Two ranges [a_in, a_out) and [b_in, b_out) overlap when a_in < b_out AND a_out > b_in.
        # Check-out day is free for the next guest, so the comparison is strict.
        return Booking.objects.filter(
            listing_id=listing_id,
            status__in=statuses,
            check_in__lt=check_out,
            check_out__gt=check_in,
        ).exists()

    @staticmethod
    def create(*, listing: Listing, tenant, check_in: date, check_out: date,
               price_per_night: Decimal, total_price: Decimal) -> Booking:
        return Booking.objects.create(
            listing=listing, tenant=tenant, check_in=check_in, check_out=check_out,
            price_per_night=price_per_night, total_price=total_price,
        )

    def find_for_tenant(self, tenant_id: int, conditions: Q) -> QuerySet[Booking]:
        return self._base().filter(conditions, tenant_id=tenant_id).order_by('-check_in', '-id')

    def find_for_listing_owner(self, owner_id: int, conditions: Q) -> QuerySet[Booking]:
        return self._base().filter(conditions, listing__owner_id=owner_id).order_by('check_in', 'id')

    @staticmethod
    def update_status(booking: Booking, status: str) -> Booking:
        booking.status = status
        booking.save(update_fields=['status', 'updated_at'])
        return booking
