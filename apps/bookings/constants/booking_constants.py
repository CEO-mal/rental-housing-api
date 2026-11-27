from apps.bookings.choices import BookingStatus

# Stay limits
MAX_NIGHTS = 90
MAX_DAYS_IN_ADVANCE = 365

# A confirmed booking can be cancelled at the latest this many days before check-in.
# A pending booking can be cancelled any time before check-in.
CANCELLATION_DEADLINE_DAYS = 2

# Bookings in these statuses block the dates for other guests.
BLOCKING_STATUSES = (BookingStatus.PENDING, BookingStatus.CONFIRMED)

# Status machine: from -> allowed targets
ALLOWED_TRANSITIONS = {
    BookingStatus.PENDING: {BookingStatus.CONFIRMED, BookingStatus.REJECTED, BookingStatus.CANCELLED},
    BookingStatus.CONFIRMED: {BookingStatus.CANCELLED},
    BookingStatus.REJECTED: set(),
    BookingStatus.CANCELLED: set(),
}

# Pagination
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 50
