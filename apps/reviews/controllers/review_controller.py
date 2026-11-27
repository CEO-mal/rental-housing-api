"""HTTP layer for reviews: accept request, validate with DTO, call the service, respond."""

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.reviews.dto import ReviewCreateDTO, ReviewDTO, ReviewQueryDTO, ReviewUpdateDTO
from apps.reviews.paginators import ReviewPaginator
from apps.reviews.services import ReviewService
from apps.users.permissions import IsTenant

ReviewPageDTO = inline_serializer('ReviewPage', fields={
    'average_rating': serializers.DecimalField(max_digits=3, decimal_places=2, allow_null=True),
    'reviews_count': serializers.IntegerField(),
    'count': serializers.IntegerField(),
    'next': serializers.URLField(allow_null=True),
    'previous': serializers.URLField(allow_null=True),
    'results': ReviewDTO(many=True),
})


class ListingReviewsController(APIView):
    service = ReviewService()

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsTenant()]
        return [AllowAny()]

    @extend_schema(parameters=[ReviewQueryDTO], responses={200: ReviewPageDTO})
    def get(self, request, listing_id: int):
        query = ReviewQueryDTO(data=request.query_params)
        query.is_valid(raise_exception=True)
        reviews, summary = self.service.list_for_listing(listing_id, request.user, query.validated_data['ordering'])

        paginator = ReviewPaginator()
        page = paginator.paginate_queryset(reviews, request, view=self)
        return paginator.get_paginated_response_with_summary(ReviewDTO(page, many=True).data, summary)

    @extend_schema(request=ReviewCreateDTO, responses={201: ReviewDTO})
    def post(self, request, listing_id: int):
        dto = ReviewCreateDTO(data=request.data)
        dto.is_valid(raise_exception=True)
        review = self.service.create(request.user, listing_id, **dto.validated_data)
        return Response(ReviewDTO(review).data, status=status.HTTP_201_CREATED)


class ReviewDetailController(APIView):
    permission_classes = [IsAuthenticated]
    service = ReviewService()

    @extend_schema(request=ReviewUpdateDTO, responses={200: ReviewDTO})
    def patch(self, request, review_id: int):
        dto = ReviewUpdateDTO(data=request.data, partial=True)
        dto.is_valid(raise_exception=True)
        review = self.service.update(review_id, request.user, dict(dto.validated_data))
        return Response(ReviewDTO(review).data)

    @extend_schema(responses={204: None})
    def delete(self, request, review_id: int):
        self.service.delete(review_id, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
