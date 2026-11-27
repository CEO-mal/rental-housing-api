"""Booking business rules: date policy, overlaps, prices, status changes, cancellation."""

from datetime import date, timedelta
from decimal import Decimal

from django.db import transaction
from django.db.models import QuerySet
from django.utils import timezone

from apps.bookings.choices import BookingStatus
from apps.bookings.constants import booking_constants as c
from apps.bookings.errors import (
    BookingAccessDeniedError,
    BookingDatesError,
    BookingExpiredError,
    BookingNotFoundError,
    CancellationDeadlinePassedError,
    DatesUnavailableError,
    InvalidStatusTransitionError,
    OwnListingBookingError,
)
from apps.bookings.filters import BookingFilter
from apps.bookings.models import Booking
from apps.bookings.repositories import BookingRepository
from apps.listings.errors import ListingNotFoundError


class BookingService:
    def __init__(self, repository: BookingRepository | None = None, booking_filter: BookingFilter | None = None):
        self.repository = repository or BookingRepository()
        self.filter = booking_filter or BookingFilter()

    # --- Create ---------------------------------------------------------------

    def create(self, tenant, listing_id: int, check_in: date, check_out: date) -> Booking:
        self.validate_dates(check_in, check_out, today=timezone.localdate())

        with transaction.atomic():
            listing = self.repository.get_listing_for_update(listing_id)
            if listing is None or not listing.is_active:
                raise ListingNotFoundError()
            if listing.owner_id == tenant.id:
                raise OwnListingBookingError()
            if self.repository.has_overlap(listing.id, check_in, check_out, c.BLOCKING_STATUSES):
                raise DatesUnavailableError()

            nights = self.calculate_nights(check_in, check_out)
            return self.repository.create(
                listing=listing,
                tenant=tenant,
                check_in=check_in,
                check_out=check_out,
                price_per_night=listing.price,
                total_price=self.calculate_total(listing.price, nights),
            )

    # --- Read -----------------------------------------------------------------

    def list_for_tenant(self, tenant, params: dict) -> QuerySet[Booking]:
        conditions = self.filter.build_conditions(params, timezone.localdate())
        return self.repository.find_for_tenant(tenant.id, conditions)

    def list_for_listing_owner(self, owner, params: dict) -> QuerySet[Booking]:
        conditions = self.filter.build_conditions(params, timezone.localdate())
        return self.repository.find_for_listing_owner(owner.id, conditions)

    def get_for_user(self, booking_id: int, user) -> Booking:
        """A booking is visible only to its tenant and to the owner of the listing."""
        booking = self.repository.get_by_id(booking_id)
        if booking is None or not self._is_participant(booking, user):
            raise BookingNotFoundError()
        return booking

    # --- Status changes -------------------------------------------------------

    def cancel(self, booking_id: int, user) -> Booking:
        with transaction.atomic():
            booking = self._get_participant_booking_for_update(booking_id, user)
            if booking.tenant_id != user.id:
                raise BookingAccessDeniedError('Only the tenant can cancel a booking.')
            self._check_transition(booking.status, BookingStatus.CANCELLED)
            if not self.can_cancel(booking, timezone.localdate()):
                raise CancellationDeadlinePassedError()
            return self.repository.update_status(booking, BookingStatus.CANCELLED)

    def confirm(self, booking_id: int, user) -> Booking:
        return self._decide(booking_id, user, BookingStatus.CONFIRMED)

    def reject(self, booking_id: int, user) -> Booking:
        return self._decide(booking_id, user, BookingStatus.REJECTED)

    def _decide(self, booking_id: int, user, target: str) -> Booking:
        """Landlord confirms or rejects a pending request."""
        with transaction.atomic():
            booking = self._get_participant_booking_for_update(booking_id, user)
            if booking.listing.owner_id != user.id:
                raise BookingAccessDeniedError('Only the listing owner can confirm or reject a booking.')
            self._check_transition(booking.status, target)
            if booking.check_in < timezone.localdate():
                raise BookingExpiredError()
            return self.repository.update_status(booking, target)

    # --- Rules (pure functions, easy to unit-test) ----------------------------

    @staticmethod
    def validate_dates(check_in: date, check_out: date, today: date) -> None:
        if check_out <= check_in:
            raise BookingDatesError('Check-out must be after check-in.')
        if check_in < today:
            raise BookingDatesError('Check-in cannot be in the past.')
        if check_in > today + timedelta(days=c.MAX_DAYS_IN_ADVANCE):
            raise BookingDatesError(f'Bookings are possible at most {c.MAX_DAYS_IN_ADVANCE} days in advance.')
        if (check_out - check_in).days > c.MAX_NIGHTS:
            raise BookingDatesError(f'A stay cannot be longer than {c.MAX_NIGHTS} nights.')

    @staticmethod
    def calculate_nights(check_in: date, check_out: date) -> int:
        return (check_out - check_in).days

    @staticmethod
    def calculate_total(price_per_night: Decimal, nights: int) -> Decimal:
        return (price_per_night * nights).quantize(Decimal('0.01'))

    @staticmethod
    def cancellation_deadline(booking: Booking) -> date:
        """Last day on which a confirmed booking can still be cancelled."""
        return booking.check_in - timedelta(days=c.CANCELLATION_DEADLINE_DAYS)

    def can_cancel(self, booking: Booking, today: date) -> bool:
        if booking.status == BookingStatus.PENDING:
            return today < booking.check_in
        if booking.status == BookingStatus.CONFIRMED:
            return today <= self.cancellation_deadline(booking)
        return False

    # --- Helpers --------------------------------------------------------------

    @staticmethod
    def _check_transition(current: str, target: str) -> None:
        if target not in c.ALLOWED_TRANSITIONS.get(current, set()):
            raise InvalidStatusTransitionError(current, target)

    def _get_participant_booking_for_update(self, booking_id: int, user) -> Booking:
        booking = self.repository.get_by_id_for_update(booking_id)
        if booking is None or not self._is_participant(booking, user):
            raise BookingNotFoundError()
        return booking

    @staticmethod
    def _is_participant(booking: Booking, user) -> bool:
        return user.id in (booking.tenant_id, booking.listing.owner_id)
