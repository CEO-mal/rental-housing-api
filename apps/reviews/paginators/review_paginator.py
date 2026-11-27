from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from apps.reviews.constants.review_constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE


class ReviewPaginator(PageNumberPagination):
    page_size = DEFAULT_PAGE_SIZE
    page_size_query_param = 'page_size'
    max_page_size = MAX_PAGE_SIZE

    def get_paginated_response_with_summary(self, data, summary: dict) -> Response:
        """Standard page plus the listing's rating summary."""
        response = self.get_paginated_response(data)
        response.data = {**summary, **response.data}
        return response
