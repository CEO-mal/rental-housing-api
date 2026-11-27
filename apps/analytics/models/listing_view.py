from django.conf import settings
from django.db import models


class ListingView(models.Model):
    """One view of a listing's detail page. Anonymous views are stored with user=NULL."""

    listing = models.ForeignKey('listings.Listing', on_delete=models.CASCADE, related_name='views')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='listing_views',
    )
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'listing_views'
        ordering = ['-viewed_at']
        indexes = [
            models.Index(fields=['listing', 'viewed_at']),
            models.Index(fields=['viewed_at']),
        ]

    def __str__(self):
        return f'Listing {self.listing_id} viewed at {self.viewed_at:%Y-%m-%d %H:%M}'
