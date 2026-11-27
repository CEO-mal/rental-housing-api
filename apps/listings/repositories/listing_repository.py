"""Database queries for listings. Receives already validated data, no business rules."""

from django.db.models import Q, QuerySet

from apps.listings.models import Listing


class ListingRepository:
    @staticmethod
    def _base() -> QuerySet[Listing]:
        return Listing.objects.select_related('owner')

    def get_by_id(self, listing_id: int) -> Listing | None:
        return self._base().filter(pk=listing_id).first()

    def find_active(self, conditions: Q, ordering: tuple[str, ...]) -> QuerySet[Listing]:
        return self._base().filter(conditions, is_active=True).order_by(*ordering)

    def find_by_owner(self, owner_id: int, ordering: tuple[str, ...]) -> QuerySet[Listing]:
        return self._base().filter(owner_id=owner_id).order_by(*ordering)

    @staticmethod
    def create(*, owner, **data) -> Listing:
        return Listing.objects.create(owner=owner, **data)

    @staticmethod
    def update(listing: Listing, data: dict) -> Listing:
        for field, value in data.items():
            setattr(listing, field, value)
        listing.save(update_fields=[*data.keys(), 'updated_at'])
        return listing

    @staticmethod
    def delete(listing: Listing) -> None:
        listing.delete()
