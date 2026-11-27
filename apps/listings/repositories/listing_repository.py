"""Database queries for listings. Receives already validated data, no business rules."""

from django.db.models import Avg, Count, DecimalField, IntegerField, OuterRef, Q, QuerySet, Subquery
from django.db.models.functions import Coalesce

from apps.analytics.models import ListingView
from apps.listings.models import Listing
from apps.reviews.models import Review


def _count_subquery(model, field: str = 'listing') -> Coalesce:
    """COUNT(*) of related rows as a correlated subquery.

    Subqueries instead of JOIN + Count: two JOINs (views and reviews) would multiply rows.
    """
    counts = (
        model.objects.filter(**{field: OuterRef('pk')})
        .order_by()
        .values(field)
        .annotate(total=Count('pk'))
        .values('total')
    )
    return Coalesce(Subquery(counts, output_field=IntegerField()), 0)


def _average_rating_subquery() -> Subquery:
    averages = (
        Review.objects.filter(listing=OuterRef('pk'))
        .order_by()
        .values('listing')
        .annotate(avg=Avg('rating'))
        .values('avg')
    )
    return Subquery(averages, output_field=DecimalField(max_digits=3, decimal_places=2))


class ListingRepository:
    @staticmethod
    def _base() -> QuerySet[Listing]:
        return Listing.objects.select_related('owner').annotate(
            views_count=_count_subquery(ListingView),
            reviews_count=_count_subquery(Review),
            average_rating=_average_rating_subquery(),
        )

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
