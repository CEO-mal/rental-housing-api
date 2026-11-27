from django.urls import path

from apps.bookings.controllers import (
    BookingCancelController,
    BookingConfirmController,
    BookingDetailController,
    BookingListCreateController,
    BookingRejectController,
    BookingRequestsController,
)

urlpatterns = [
    path('', BookingListCreateController.as_view(), name='booking-list'),
    path('requests/', BookingRequestsController.as_view(), name='booking-requests'),
    path('<int:booking_id>/', BookingDetailController.as_view(), name='booking-detail'),
    path('<int:booking_id>/cancel/', BookingCancelController.as_view(), name='booking-cancel'),
    path('<int:booking_id>/confirm/', BookingConfirmController.as_view(), name='booking-confirm'),
    path('<int:booking_id>/reject/', BookingRejectController.as_view(), name='booking-reject'),
]
