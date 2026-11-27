from django.db import models


class ReviewOrdering(models.TextChoices):
    NEWEST = '-created_at', 'Newest first'
    OLDEST = 'created_at', 'Oldest first'
    RATING_HIGH = '-rating', 'Highest rating first'
    RATING_LOW = 'rating', 'Lowest rating first'
