"""Search history and listing view statistics."""

from datetime import timedelta

from django.db.models import QuerySet
from django.utils import timezone

from apps.analytics.constants import analytics_constants as c
from apps.analytics.repositories import AnalyticsRepository
from apps.listings.models import Listing


class AnalyticsService:
    def __init__(self, repository: AnalyticsRepository | None = None):
        self.repository = repository or AnalyticsRepository()

    # --- Recording ------------------------------------------------------------

    def record_search(self, user, raw_keyword: str | None) -> None:
        keyword = self.normalize_keyword(raw_keyword)
        if keyword is None:
            return
        self.repository.create_search(user_id=self._user_id(user), keyword=keyword)

    def record_view(self, listing: Listing, user) -> None:
        """Owner's own views are not counted: they would inflate popularity."""
        user_id = self._user_id(user)
        if user_id is not None and user_id == listing.owner_id:
            return
        self.repository.create_view(listing_id=listing.id, user_id=user_id)

    # --- Reading --------------------------------------------------------------

    def popular_searches(self, days: int, limit: int) -> list[dict]:
        return self.repository.popular_keywords(self._since(days), limit)

    def my_searches(self, user, limit: int) -> list[dict]:
        return self.repository.user_keywords(user.id, limit)

    def clear_my_searches(self, user) -> int:
        return self.repository.delete_user_searches(user.id)

    def popular_listings(self, days: int, limit: int) -> QuerySet[Listing]:
        return self.repository.most_viewed_listings(self._since(days), limit)

    # --- Rules ----------------------------------------------------------------

    @staticmethod
    def normalize_keyword(raw: str | None) -> str | None:
        """'  Berlin   Mitte ' -> 'berlin mitte'; too short or empty -> None."""
        if not raw:
            return None
        keyword = ' '.join(raw.split()).lower()[:c.KEYWORD_MAX_LENGTH]
        return keyword if len(keyword) >= c.KEYWORD_MIN_LENGTH else None

    @staticmethod
    def _since(days: int):
        return timezone.now() - timedelta(days=days)

    @staticmethod
    def _user_id(user) -> int | None:
        return user.id if user is not None and user.is_authenticated else None
