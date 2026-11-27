from rest_framework import serializers

from apps.listings.choices import PropertyType
from apps.listings.constants import filter_constants as f
from apps.listings.constants import listing_constants as c
from apps.listings.models import Listing


class OwnerShortDTO(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class ListingDTO(serializers.ModelSerializer):
    """Output representation of a listing.

    views_count / reviews_count / average_rating come from repository annotations;
    a freshly created listing has no annotations, so defaults are used.
    """

    owner = OwnerShortDTO(read_only=True)
    views_count = serializers.SerializerMethodField()
    reviews_count = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()

    class Meta:
        model = Listing
        fields = (
            'id', 'owner', 'title', 'description',
            'city', 'district', 'postal_code',
            'price', 'rooms', 'property_type',
            'views_count', 'reviews_count', 'average_rating',
            'is_active', 'created_at', 'updated_at',
        )
        read_only_fields = fields

    def get_views_count(self, listing: Listing) -> int:
        return getattr(listing, 'views_count', 0)

    def get_reviews_count(self, listing: Listing) -> int:
        return getattr(listing, 'reviews_count', 0)

    def get_average_rating(self, listing: Listing) -> str | None:
        value = getattr(listing, 'average_rating', None)
        return f'{value:.2f}' if value is not None else None


class ListingInputDTO(serializers.ModelSerializer):
    """Input for create (all required) and update (partial=True)."""

    class Meta:
        model = Listing
        fields = (
            'title', 'description', 'city', 'district', 'postal_code',
            'price', 'rooms', 'property_type',
        )

    def validate_title(self, value: str) -> str:
        value = value.strip()
        if len(value) < c.TITLE_MIN_LENGTH:
            raise serializers.ValidationError(
                f'Title must be at least {c.TITLE_MIN_LENGTH} characters.'
            )
        return value

    def validate_city(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError('City cannot be empty.')
        return value

    def validate_district(self, value: str) -> str:
        return value.strip()


class ListingStatusDTO(serializers.Serializer):
    is_active = serializers.BooleanField()


class ListingQueryDTO(serializers.Serializer):
    """Validates query parameters of the listing search."""

    search = serializers.CharField(required=False, allow_blank=True, max_length=100)
    location = serializers.CharField(required=False, allow_blank=True, max_length=100)
    price_min = serializers.DecimalField(
        required=False, max_digits=c.PRICE_MAX_DIGITS, decimal_places=c.PRICE_DECIMAL_PLACES, min_value=0,
    )
    price_max = serializers.DecimalField(
        required=False, max_digits=c.PRICE_MAX_DIGITS, decimal_places=c.PRICE_DECIMAL_PLACES, min_value=0,
    )
    rooms_min = serializers.DecimalField(
        required=False, max_digits=c.ROOMS_MAX_DIGITS, decimal_places=c.ROOMS_DECIMAL_PLACES, min_value=0,
    )
    rooms_max = serializers.DecimalField(
        required=False, max_digits=c.ROOMS_MAX_DIGITS, decimal_places=c.ROOMS_DECIMAL_PLACES, min_value=0,
    )
    property_type = serializers.ListField(
        child=serializers.ChoiceField(choices=PropertyType.choices), required=False,
    )
    ordering = serializers.ChoiceField(
        choices=list(f.ORDERING_MAP.keys()), required=False, default=f.DEFAULT_ORDERING,
    )

    def validate(self, attrs):
        for low, high in ((f.PRICE_MIN, f.PRICE_MAX), (f.ROOMS_MIN, f.ROOMS_MAX)):
            if low in attrs and high in attrs and attrs[low] > attrs[high]:
                raise serializers.ValidationError({low: f'{low} cannot be greater than {high}.'})
        for key in (f.SEARCH, f.LOCATION):
            if key in attrs:
                attrs[key] = attrs[key].strip()
        return attrs
