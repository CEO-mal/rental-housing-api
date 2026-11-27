from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

from apps.listings.choices import PropertyType
from apps.listings.constants import listing_constants as c


class Listing(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='listings',
    )
    title = models.CharField(max_length=c.TITLE_MAX_LENGTH)
    description = models.TextField(max_length=c.DESCRIPTION_MAX_LENGTH)

    # Location (Germany)
    city = models.CharField(max_length=c.CITY_MAX_LENGTH)
    district = models.CharField(max_length=c.DISTRICT_MAX_LENGTH, blank=True)
    postal_code = models.CharField(
        max_length=5,
        blank=True,
        validators=[RegexValidator(c.POSTAL_CODE_REGEX, 'Postal code must be 5 digits.')],
    )

    price = models.DecimalField(
        max_digits=c.PRICE_MAX_DIGITS,
        decimal_places=c.PRICE_DECIMAL_PLACES,
        validators=[MinValueValidator(c.PRICE_MIN), MaxValueValidator(c.PRICE_MAX)],
        help_text='Price per night, EUR.',
    )
    rooms = models.DecimalField(
        max_digits=c.ROOMS_MAX_DIGITS,
        decimal_places=c.ROOMS_DECIMAL_PLACES,
        validators=[MinValueValidator(c.ROOMS_MIN), MaxValueValidator(c.ROOMS_MAX)],
    )
    property_type = models.CharField(max_length=20, choices=PropertyType.choices)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'listings'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['is_active', 'price']),
            models.Index(fields=['is_active', 'created_at']),
            models.Index(fields=['city']),
        ]

    def __str__(self):
        return f'{self.title} ({self.city})'
