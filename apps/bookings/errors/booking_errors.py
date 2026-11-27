from apps.common.errors import ConflictError, NotFoundError, PermissionDeniedError, ValidationAppError


class BookingNotFoundError(NotFoundError):
    default_message = 'Booking not found.'
    code = 'booking_not_found'


class BookingAccessDeniedError(PermissionDeniedError):
    default_message = 'You cannot perform this action on this booking.'
    code = 'booking_access_denied'


class BookingDatesError(ValidationAppError):
    default_message = 'Invalid booking dates.'
    code = 'invalid_booking_dates'


class OwnListingBookingError(ValidationAppError):
    default_message = 'You cannot book your own listing.'
    code = 'own_listing_booking'


class DatesUnavailableError(ConflictError):
    default_message = 'The listing is already booked for these dates.'
    code = 'dates_unavailable'


class InvalidStatusTransitionError(ConflictError):
    code = 'invalid_status_transition'

    def __init__(self, current: str, target: str):
        super().__init__(f'Cannot change booking status from "{current}" to "{target}".')


class CancellationDeadlinePassedError(ConflictError):
    default_message = 'The cancellation deadline for this booking has passed.'
    code = 'cancellation_deadline_passed'


class BookingExpiredError(ConflictError):
    default_message = 'The check-in date has already passed.'
    code = 'booking_expired'
