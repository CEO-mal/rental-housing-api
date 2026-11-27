"""Builds search / filter conditions and ordering from already validated parameters."""

from django.db.models import Q

from apps.listings.constants import filter_constants as f


class ListingFilter:
    @staticmethod
    def build_conditions(params: dict) -> Q:
        conditions = Q()

        if search := params.get(f.SEARCH):
            conditions &= Q(title__icontains=search) | Q(description__icontains=search)

        if location := params.get(f.LOCATION):
            conditions &= (
                Q(city__icontains=location)
                | Q(district__icontains=location)
                | Q(postal_code__startswith=location)
            )

        if f.PRICE_MIN in params:
            conditions &= Q(price__gte=params[f.PRICE_MIN])
        if f.PRICE_MAX in params:
            conditions &= Q(price__lte=params[f.PRICE_MAX])
        if f.ROOMS_MIN in params:
            conditions &= Q(rooms__gte=params[f.ROOMS_MIN])
        if f.ROOMS_MAX in params:
            conditions &= Q(rooms__lte=params[f.ROOMS_MAX])

        if property_types := params.get(f.PROPERTY_TYPE):
            conditions &= Q(property_type__in=property_types)

        return conditions

    @staticmethod
    def build_ordering(value: str | None) -> tuple[str, ...]:
        return f.ORDERING_MAP.get(value or f.DEFAULT_ORDERING, f.ORDERING_MAP[f.DEFAULT_ORDERING])
