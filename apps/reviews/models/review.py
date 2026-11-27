from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from apps.reviews.constants.review_constants import RATING_MAX, RATING_MIN, TEXT_MAX_LENGTH


class Review(models.Model):
    listing = models.ForeignKey('listings.Listing', on_delete=models.CASCADE, related_name='reviews')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    # One review per stay: the booking proves that the author really lived there.
    booking = models.OneToOneField('bookings.Booking', on_delete=models.CASCADE, related_name='review')

    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(RATING_MIN), MaxValueValidator(RATING_MAX)],
    )
    text = models.TextField(max_length=TEXT_MAX_LENGTH)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'reviews'
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=RATING_MIN, rating__lte=RATING_MAX),
                name='review_rating_range',
            ),
        ]
        indexes = [
            models.Index(fields=['listing', 'created_at']),
        ]

    def __str__(self):
        return f'Review #{self.pk}: listing {self.listing_id}, {self.rating}/5'
