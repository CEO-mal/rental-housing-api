"""HTTP layer for analytics: validate query params, call the service, respond."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.dto import KeywordStatDTO, LimitQueryDTO, PeriodQueryDTO, PopularListingDTO
from apps.analytics.services import AnalyticsService


class PopularSearchesController(APIView):
    """Most frequent search keywords for the last N days."""

    permission_classes = [AllowAny]
    service = AnalyticsService()

    @extend_schema(parameters=[PeriodQueryDTO], responses={200: KeywordStatDTO(many=True)})
    def get(self, request):
        query = PeriodQueryDTO(data=request.query_params)
        query.is_valid(raise_exception=True)
        stats = self.service.popular_searches(**query.validated_data)
        return Response(KeywordStatDTO(stats, many=True).data)


class MySearchesController(APIView):
    """Current user's search history."""

    permission_classes = [IsAuthenticated]
    service = AnalyticsService()

    @extend_schema(parameters=[LimitQueryDTO], responses={200: KeywordStatDTO(many=True)})
    def get(self, request):
        query = LimitQueryDTO(data=request.query_params)
        query.is_valid(raise_exception=True)
        stats = self.service.my_searches(request.user, **query.validated_data)
        return Response(KeywordStatDTO(stats, many=True).data)

    @extend_schema(responses={204: None})
    def delete(self, request):
        self.service.clear_my_searches(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PopularListingsController(APIView):
    """Active listings with the most views for the last N days."""

    permission_classes = [AllowAny]
    service = AnalyticsService()

    @extend_schema(parameters=[PeriodQueryDTO], responses={200: PopularListingDTO(many=True)})
    def get(self, request):
        query = PeriodQueryDTO(data=request.query_params)
        query.is_valid(raise_exception=True)
        listings = self.service.popular_listings(**query.validated_data)
        return Response(PopularListingDTO(listings, many=True).data)
