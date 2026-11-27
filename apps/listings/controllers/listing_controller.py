"""HTTP layer for listings: accept request, validate with DTO, call the service, respond."""

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.listings.constants import filter_constants as f
from apps.listings.dto import ListingDTO, ListingInputDTO, ListingQueryDTO, ListingStatusDTO
from apps.listings.paginators import ListingPaginator
from apps.listings.services import ListingService
from apps.users.permissions import IsLandlord

LIST_PARAMETERS = [
    OpenApiParameter(f.SEARCH, str, description='Keywords in title and description'),
    OpenApiParameter(f.LOCATION, str, description='City, district or postal code'),
    OpenApiParameter(f.PRICE_MIN, float),
    OpenApiParameter(f.PRICE_MAX, float),
    OpenApiParameter(f.ROOMS_MIN, float),
    OpenApiParameter(f.ROOMS_MAX, float),
    OpenApiParameter(f.PROPERTY_TYPE, str, many=True, description='Repeat to select several types'),
    OpenApiParameter(f.ORDERING, str, enum=list(f.ORDERING_MAP.keys())),
    OpenApiParameter('page', int),
    OpenApiParameter(f.PAGE_SIZE_QUERY_PARAM, int),
]


class ListingListCreateController(APIView):
    service = ListingService()

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsLandlord()]
        return [AllowAny()]

    @extend_schema(parameters=LIST_PARAMETERS, responses={200: ListingDTO(many=True)})
    def get(self, request):
        query = ListingQueryDTO(data=request.query_params)
        query.is_valid(raise_exception=True)
        is_first_page = request.query_params.get('page') in (None, '', '1')
        listings = self.service.search(query.validated_data, request.user, record_history=is_first_page)

        paginator = ListingPaginator()
        page = paginator.paginate_queryset(listings, request, view=self)
        return paginator.get_paginated_response(ListingDTO(page, many=True).data)

    @extend_schema(request=ListingInputDTO, responses={201: ListingDTO})
    def post(self, request):
        dto = ListingInputDTO(data=request.data)
        dto.is_valid(raise_exception=True)
        listing = self.service.create(request.user, dto.validated_data)
        return Response(ListingDTO(listing).data, status=status.HTTP_201_CREATED)


class ListingDetailController(APIView):
    service = ListingService()

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated(), IsLandlord()]

    @extend_schema(responses={200: ListingDTO})
    def get(self, request, listing_id: int):
        listing = self.service.view(listing_id, request.user)
        return Response(ListingDTO(listing).data)

    @extend_schema(request=ListingInputDTO, responses={200: ListingDTO})
    def put(self, request, listing_id: int):
        return self._update(request, listing_id, partial=False)

    @extend_schema(request=ListingInputDTO, responses={200: ListingDTO})
    def patch(self, request, listing_id: int):
        return self._update(request, listing_id, partial=True)

    @extend_schema(responses={204: None})
    def delete(self, request, listing_id: int):
        self.service.delete(listing_id, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _update(self, request, listing_id: int, partial: bool):
        dto = ListingInputDTO(data=request.data, partial=partial)
        dto.is_valid(raise_exception=True)
        listing = self.service.update(listing_id, request.user, dto.validated_data)
        return Response(ListingDTO(listing).data)


class ListingStatusController(APIView):
    permission_classes = [IsAuthenticated, IsLandlord]
    service = ListingService()

    @extend_schema(request=ListingStatusDTO, responses={200: ListingDTO})
    def patch(self, request, listing_id: int):
        dto = ListingStatusDTO(data=request.data)
        dto.is_valid(raise_exception=True)
        listing = self.service.set_active(listing_id, request.user, dto.validated_data['is_active'])
        return Response(ListingDTO(listing).data)


class MyListingsController(APIView):
    permission_classes = [IsAuthenticated, IsLandlord]
    service = ListingService()

    @extend_schema(
        parameters=[OpenApiParameter(f.ORDERING, str, enum=list(f.ORDERING_MAP.keys()))],
        responses={200: ListingDTO(many=True)},
    )
    def get(self, request):
        listings = self.service.get_owner_listings(request.user, request.query_params.get(f.ORDERING))
        paginator = ListingPaginator()
        page = paginator.paginate_queryset(listings, request, view=self)
        return paginator.get_paginated_response(ListingDTO(page, many=True).data)
