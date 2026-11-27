"""Review rules: only guests with an ended confirmed stay, one review per stay."""

from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.utils import timezone

from apps.listings.services import ListingService
from apps.reviews.errors import (
    AlreadyReviewedError,
    NotReviewAuthorError,
    ReviewNotAllowedError,
    ReviewNotFoundError,
)
from apps.reviews.models import Review
from apps.reviews.repositories import ReviewRepository


class ReviewService:
    def __init__(self, repository: ReviewRepository | None = None, listing_service: ListingService | None = None):
        self.repository = repository or ReviewRepository()
        self.listing_service = listing_service or ListingService()

    def list_for_listing(self, listing_id: int, user, ordering: str) -> tuple[QuerySet[Review], dict]:
        listing = self.listing_service.get_visible(listing_id, user)  # 404 for hidden listings
        reviews = self.repository.find_for_listing(listing.id, ordering)
        return reviews, self.repository.rating_summary(listing.id)

    def create(self, user, listing_id: int, rating: int, text: str) -> Review:
        listing = self.listing_service.get_visible(listing_id, user)
        today = timezone.localdate()

        booking = self.repository.find_unreviewed_stay(listing.id, user.id, today)
        if booking is None:
            if self.repository.has_finished_stay(listing.id, user.id, today):
                raise AlreadyReviewedError()
            raise ReviewNotAllowedError()

        try:
            # A savepoint, so a duplicate request (unique booking_id) does not break the outer transaction.
            with transaction.atomic():
                return self.repository.create(booking=booking, rating=rating, text=text.strip())
        except IntegrityError as exc:
            raise AlreadyReviewedError() from exc

    def update(self, review_id: int, user, data: dict) -> Review:
        review = self._get_own(review_id, user)
        if 'text' in data:
            data['text'] = data['text'].strip()
        return self.repository.update(review, data) if data else review

    def delete(self, review_id: int, user) -> None:
        self.repository.delete(self._get_own(review_id, user))

    def _get_own(self, review_id: int, user) -> Review:
        review = self.repository.get_by_id(review_id)
        if review is None:
            raise ReviewNotFoundError()
        if review.author_id != user.id:
            raise NotReviewAuthorError()
        return review
