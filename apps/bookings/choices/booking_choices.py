from django.db import models


class BookingStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'          # waiting for the landlord
    CONFIRMED = 'confirmed', 'Confirmed'
    REJECTED = 'rejected', 'Rejected'       # by the landlord
    CANCELLED = 'cancelled', 'Cancelled'    # by the tenant


class BookingScope(models.TextChoices):
    """Groups for the booking list. 'Completed' is derived from dates, not stored."""

    ALL = 'all', 'All'
    ACTIVE = 'active', 'Active'             # pending / confirmed, not finished yet
    COMPLETED = 'completed', 'Completed'    # confirmed and check-out date has passed
    CANCELLED = 'cancelled', 'Cancelled'    # cancelled or rejected
