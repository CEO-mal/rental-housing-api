"""Database queries for reviews. Receives already validated data, no business rules."""

from datetime import date
from decimal import Decimal

from django.db.models import Avg, Count, QuerySet

from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.reviews.models import Review


class ReviewRepository:
    @staticmethod
    def _base() -> QuerySet[Review]:
        return Review.objects.select_related('author', 'booking')

    def get_by_id(self, review_id: int) -> Review | None:
        return self._base().filter(pk=review_id).first()

    def find_for_listing(self, listing_id: int, ordering: str) -> QuerySet[Review]:
        return self._base().filter(listing_id=listing_id).order_by(ordering, '-id')

    @staticmethod
    def rating_summary(listing_id: int) -> dict:
        result = Review.objects.filter(listing_id=listing_id).aggregate(
            average_rating=Avg('rating'), reviews_count=Count('id'),
        )
        average = result['average_rating']
        result['average_rating'] = Decimal(str(average)).quantize(Decimal('0.01')) if average is not None else None
        return result

    @staticmethod
    def _finished_stays(listing_id: int, tenant_id: int, today: date) -> QuerySet[Booking]:
        return Booking.objects.filter(
            listing_id=listing_id,
            tenant_id=tenant_id,
            status=BookingStatus.CONFIRMED,
            check_out__lte=today,
        )

    def has_finished_stay(self, listing_id: int, tenant_id: int, today: date) -> bool:
        return self._finished_stays(listing_id, tenant_id, today).exists()

    def find_unreviewed_stay(self, listing_id: int, tenant_id: int, today: date) -> Booking | None:
        return (
            self._finished_stays(listing_id, tenant_id, today)
            .filter(review__isnull=True)
            .order_by('check_out')
            .first()
        )

    @staticmethod
    def create(*, booking: Booking, rating: int, text: str) -> Review:
        return Review.objects.create(
            listing_id=booking.listing_id, author_id=booking.tenant_id, booking=booking,
            rating=rating, text=text,
        )

    @staticmethod
    def update(review: Review, data: dict) -> Review:
        for field, value in data.items():
            setattr(review, field, value)
        review.save(update_fields=[*data.keys(), 'updated_at'])
        return review

    @staticmethod
    def delete(review: Review) -> None:
        review.delete()
