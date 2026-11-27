"""HTTP layer for bookings: accept request, validate with DTO, call the service, respond."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.bookings.dto import BookingCreateDTO, BookingDTO, BookingQueryDTO, OwnerBookingQueryDTO
from apps.bookings.paginators import BookingPaginator
from apps.bookings.services import BookingService
from apps.users.permissions import IsLandlord, IsTenant


def paginated(request, view, queryset):
    paginator = BookingPaginator()
    page = paginator.paginate_queryset(queryset, request, view=view)
    return paginator.get_paginated_response(BookingDTO(page, many=True).data)


class BookingListCreateController(APIView):
    """Tenant: own bookings list and new booking."""

    permission_classes = [IsAuthenticated, IsTenant]
    service = BookingService()

    @extend_schema(parameters=[BookingQueryDTO], responses={200: BookingDTO(many=True)})
    def get(self, request):
        query = BookingQueryDTO(data=request.query_params)
        query.is_valid(raise_exception=True)
        return paginated(request, self, self.service.list_for_tenant(request.user, query.validated_data))

    @extend_schema(request=BookingCreateDTO, responses={201: BookingDTO})
    def post(self, request):
        dto = BookingCreateDTO(data=request.data)
        dto.is_valid(raise_exception=True)
        booking = self.service.create(request.user, **dto.validated_data)
        return Response(BookingDTO(booking).data, status=status.HTTP_201_CREATED)


class BookingRequestsController(APIView):
    """Landlord: bookings of own listings."""

    permission_classes = [IsAuthenticated, IsLandlord]
    service = BookingService()

    @extend_schema(parameters=[OwnerBookingQueryDTO], responses={200: BookingDTO(many=True)})
    def get(self, request):
        query = OwnerBookingQueryDTO(data=request.query_params)
        query.is_valid(raise_exception=True)
        return paginated(request, self, self.service.list_for_listing_owner(request.user, query.validated_data))


class BookingDetailController(APIView):
    permission_classes = [IsAuthenticated]
    service = BookingService()

    @extend_schema(responses={200: BookingDTO})
    def get(self, request, booking_id: int):
        return Response(BookingDTO(self.service.get_for_user(booking_id, request.user)).data)


class BookingCancelController(APIView):
    permission_classes = [IsAuthenticated, IsTenant]
    service = BookingService()

    @extend_schema(request=None, responses={200: BookingDTO})
    def post(self, request, booking_id: int):
        return Response(BookingDTO(self.service.cancel(booking_id, request.user)).data)


class BookingConfirmController(APIView):
    permission_classes = [IsAuthenticated, IsLandlord]
    service = BookingService()

    @extend_schema(request=None, responses={200: BookingDTO})
    def post(self, request, booking_id: int):
        return Response(BookingDTO(self.service.confirm(booking_id, request.user)).data)


class BookingRejectController(APIView):
    permission_classes = [IsAuthenticated, IsLandlord]
    service = BookingService()

    @extend_schema(request=None, responses={200: BookingDTO})
    def post(self, request, booking_id: int):
        return Response(BookingDTO(self.service.reject(booking_id, request.user)).data)
