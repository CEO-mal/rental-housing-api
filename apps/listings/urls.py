from django.urls import path

from apps.listings.controllers import (
    ListingDetailController,
    ListingListCreateController,
    ListingStatusController,
    MyListingsController,
)

urlpatterns = [
    path('', ListingListCreateController.as_view(), name='listing-list'),
    path('my/', MyListingsController.as_view(), name='listing-my'),
    path('<int:listing_id>/', ListingDetailController.as_view(), name='listing-detail'),
    path('<int:listing_id>/status/', ListingStatusController.as_view(), name='listing-status'),
]
