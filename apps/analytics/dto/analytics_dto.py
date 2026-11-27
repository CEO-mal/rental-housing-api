from rest_framework import serializers

from apps.analytics.constants import analytics_constants as c
from apps.listings.dto import ListingDTO


class LimitQueryDTO(serializers.Serializer):
    limit = serializers.IntegerField(required=False, default=c.DEFAULT_LIMIT, min_value=1, max_value=c.MAX_LIMIT)


class PeriodQueryDTO(LimitQueryDTO):
    days = serializers.IntegerField(
        required=False, default=c.DEFAULT_PERIOD_DAYS, min_value=1, max_value=c.MAX_PERIOD_DAYS,
    )


class KeywordStatDTO(serializers.Serializer):
    keyword = serializers.CharField()
    count = serializers.IntegerField()
    last_searched_at = serializers.DateTimeField()


class PopularListingDTO(ListingDTO):
    recent_views = serializers.IntegerField(read_only=True)

    class Meta(ListingDTO.Meta):
        fields = (*ListingDTO.Meta.fields, 'recent_views')
        read_only_fields = fields
