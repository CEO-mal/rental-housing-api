from django.conf import settings
from django.db import models

from apps.analytics.constants.analytics_constants import KEYWORD_MAX_LENGTH


class SearchQuery(models.Model):
    """One search by keywords. Anonymous searches are stored with user=NULL."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='search_queries',
    )
    keyword = models.CharField(max_length=KEYWORD_MAX_LENGTH)  # normalized: lower case, single spaces
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'search_queries'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['created_at', 'keyword']),
            models.Index(fields=['user', 'created_at']),
        ]

    def __str__(self):
        return f'"{self.keyword}" at {self.created_at:%Y-%m-%d %H:%M}'
