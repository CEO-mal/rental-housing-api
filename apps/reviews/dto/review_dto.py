from rest_framework import serializers

from apps.reviews.choices import ReviewOrdering
from apps.reviews.constants import review_constants as c
from apps.reviews.models import Review


class ReviewAuthorDTO(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class ReviewDTO(serializers.ModelSerializer):
    """Output representation of a review."""

    author = ReviewAuthorDTO(read_only=True)
    stay = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ('id', 'listing_id', 'author', 'rating', 'text', 'stay', 'created_at', 'updated_at')
        read_only_fields = fields

    def get_stay(self, review: Review) -> dict:
        return {'check_in': review.booking.check_in, 'check_out': review.booking.check_out}


class ReviewCreateDTO(serializers.Serializer):
    rating = serializers.IntegerField(min_value=c.RATING_MIN, max_value=c.RATING_MAX)
    text = serializers.CharField(min_length=c.TEXT_MIN_LENGTH, max_length=c.TEXT_MAX_LENGTH)


class ReviewUpdateDTO(ReviewCreateDTO):
    """Same fields, used with partial=True."""


class ReviewQueryDTO(serializers.Serializer):
    ordering = serializers.ChoiceField(
        choices=ReviewOrdering.choices, required=False, default=ReviewOrdering.NEWEST,
    )


class RatingSummaryDTO(serializers.Serializer):
    average_rating = serializers.DecimalField(max_digits=3, decimal_places=2, allow_null=True)
    reviews_count = serializers.IntegerField()
