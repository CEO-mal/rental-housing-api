from django.urls import path

from apps.reviews.controllers import ListingReviewsController, ReviewDetailController

urlpatterns = [
    path('listings/<int:listing_id>/reviews/', ListingReviewsController.as_view(), name='listing-reviews'),
    path('reviews/<int:review_id>/', ReviewDetailController.as_view(), name='review-detail'),
]
