"""Builds conditions for booking lists from validated parameters."""

from datetime import date

from django.db.models import Q

from apps.bookings.choices import BookingScope, BookingStatus
from apps.bookings.constants.booking_constants import BLOCKING_STATUSES


class BookingFilter:
    @staticmethod
    def build_conditions(params: dict, today: date) -> Q:
        conditions = Q()
        scope = params.get('scope', BookingScope.ALL)

        if scope == BookingScope.ACTIVE:
            conditions &= Q(status__in=BLOCKING_STATUSES, check_out__gte=today)
        elif scope == BookingScope.COMPLETED:
            conditions &= Q(status=BookingStatus.CONFIRMED, check_out__lt=today)
        elif scope == BookingScope.CANCELLED:
            conditions &= Q(status__in=(BookingStatus.CANCELLED, BookingStatus.REJECTED))

        if status := params.get('status'):
            conditions &= Q(status=status)
        if listing_id := params.get('listing_id'):
            conditions &= Q(listing_id=listing_id)

        return conditions
