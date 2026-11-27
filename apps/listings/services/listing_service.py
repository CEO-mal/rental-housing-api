"""Business rules for listings: visibility, ownership, search."""

from django.db.models import QuerySet

from apps.analytics.services import AnalyticsService
from apps.listings.errors import ListingNotFoundError, NotListingOwnerError
from apps.listings.filters import ListingFilter
from apps.listings.models import Listing
from apps.listings.repositories import ListingRepository


class ListingService:
    def __init__(
        self,
        repository: ListingRepository | None = None,
        listing_filter: ListingFilter | None = None,
        analytics: AnalyticsService | None = None,
    ):
        self.repository = repository or ListingRepository()
        self.filter = listing_filter or ListingFilter()
        self.analytics = analytics or AnalyticsService()

    # --- Read -----------------------------------------------------------------

    def search(self, params: dict, user=None, record_history: bool = False) -> QuerySet[Listing]:
        """Public search: only active listings, filtered and ordered.

        record_history=True saves the keywords to the search history
        (the controller passes False for page 2, 3... so one search is counted once).
        """
        if record_history:
            self.analytics.record_search(user, params.get('search'))
        conditions = self.filter.build_conditions(params)
        ordering = self.filter.build_ordering(params.get('ordering'))
        return self.repository.find_active(conditions, ordering)

    def get_owner_listings(self, owner, ordering: str | None = None) -> QuerySet[Listing]:
        """Landlord's own listings, including inactive ones."""
        return self.repository.find_by_owner(owner.id, self.filter.build_ordering(ordering))

    def get_visible(self, listing_id: int, user) -> Listing:
        """Active listings are visible to everyone, inactive ones only to the owner."""
        listing = self.repository.get_by_id(listing_id)
        if listing is None or (not listing.is_active and not self._is_owner(listing, user)):
            raise ListingNotFoundError()
        return listing

    def view(self, listing_id: int, user) -> Listing:
        """Opens a listing's detail page and counts the view."""
        listing = self.get_visible(listing_id, user)
        self.analytics.record_view(listing, user)
        return listing

    # --- Write ----------------------------------------------------------------

    def create(self, owner, data: dict) -> Listing:
        return self.repository.create(owner=owner, **data)

    def update(self, listing_id: int, user, data: dict) -> Listing:
        listing = self._get_owned(listing_id, user)
        if not data:
            return listing
        return self.repository.update(listing, data)

    def set_active(self, listing_id: int, user, is_active: bool) -> Listing:
        listing = self._get_owned(listing_id, user)
        if listing.is_active == is_active:
            return listing
        return self.repository.update(listing, {'is_active': is_active})

    def delete(self, listing_id: int, user) -> None:
        listing = self._get_owned(listing_id, user)
        self.repository.delete(listing)

    # --- Helpers --------------------------------------------------------------

    def _get_owned(self, listing_id: int, user) -> Listing:
        listing = self.repository.get_by_id(listing_id)
        if listing is None:
            raise ListingNotFoundError()
        if not self._is_owner(listing, user):
            raise NotListingOwnerError()
        return listing

    @staticmethod
    def _is_owner(listing: Listing, user) -> bool:
        return bool(user and user.is_authenticated and listing.owner_id == user.id)
