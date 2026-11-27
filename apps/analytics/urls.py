from django.urls import path

from apps.analytics.controllers import (
    MySearchesController,
    PopularListingsController,
    PopularSearchesController,
)

urlpatterns = [
    path('searches/popular/', PopularSearchesController.as_view(), name='analytics-popular-searches'),
    path('searches/my/', MySearchesController.as_view(), name='analytics-my-searches'),
    path('listings/popular/', PopularListingsController.as_view(), name='analytics-popular-listings'),
]
