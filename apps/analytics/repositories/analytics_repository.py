"""Database queries for search history and listing views. No business rules."""

from datetime import datetime

from django.db.models import Count, Max, Q, QuerySet

from apps.analytics.models import ListingView, SearchQuery
from apps.listings.models import Listing


class AnalyticsRepository:
    # --- Search history -------------------------------------------------------

    @staticmethod
    def create_search(*, user_id: int | None, keyword: str) -> SearchQuery:
        return SearchQuery.objects.create(user_id=user_id, keyword=keyword)

    @staticmethod
    def popular_keywords(since: datetime, limit: int) -> list[dict]:
        return list(
            SearchQuery.objects.filter(created_at__gte=since)
            .values('keyword')
            .annotate(count=Count('id'), last_searched_at=Max('created_at'))
            .order_by('-count', '-last_searched_at')[:limit]
        )

    @staticmethod
    def user_keywords(user_id: int, limit: int) -> list[dict]:
        """User's recent searches, one row per keyword, newest first."""
        return list(
            SearchQuery.objects.filter(user_id=user_id)
            .values('keyword')
            .annotate(count=Count('id'), last_searched_at=Max('created_at'))
            .order_by('-last_searched_at')[:limit]
        )

    @staticmethod
    def delete_user_searches(user_id: int) -> int:
        deleted, _ = SearchQuery.objects.filter(user_id=user_id).delete()
        return deleted

    # --- Listing views --------------------------------------------------------

    @staticmethod
    def create_view(*, listing_id: int, user_id: int | None) -> ListingView:
        return ListingView.objects.create(listing_id=listing_id, user_id=user_id)

    @staticmethod
    def most_viewed_listings(since: datetime, limit: int) -> QuerySet[Listing]:
        return (
            Listing.objects.select_related('owner')
            .filter(is_active=True)
            .annotate(recent_views=Count('views', filter=Q(views__viewed_at__gte=since)))
            .filter(recent_views__gt=0)
            .order_by('-recent_views', '-created_at')[:limit]
        )
