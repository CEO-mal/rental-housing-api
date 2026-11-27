from django.conf import settings
from django.db import models
from django.db.models import F, Q

from apps.bookings.choices import BookingStatus


class Booking(models.Model):
    listing = models.ForeignKey('listings.Listing', on_delete=models.CASCADE, related_name='bookings')
    tenant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')

    check_in = models.DateField()
    check_out = models.DateField()

    # Price is copied at booking time: later price changes must not affect existing bookings.
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)

    status = models.CharField(max_length=20, choices=BookingStatus.choices, default=BookingStatus.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'bookings'
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(condition=Q(check_out__gt=F('check_in')), name='booking_check_out_after_check_in'),
        ]
        indexes = [
            models.Index(fields=['listing', 'status', 'check_in', 'check_out']),
            models.Index(fields=['tenant', 'status']),
        ]

    def __str__(self):
        return f'Booking #{self.pk}: listing {self.listing_id}, {self.check_in} - {self.check_out} ({self.status})'

    @property
    def nights(self) -> int:
        return (self.check_out - self.check_in).days
