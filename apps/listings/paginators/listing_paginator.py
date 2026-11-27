from rest_framework.pagination import PageNumberPagination

from apps.listings.constants import filter_constants as f


class ListingPaginator(PageNumberPagination):
    page_size = f.DEFAULT_PAGE_SIZE
    page_size_query_param = f.PAGE_SIZE_QUERY_PARAM
    max_page_size = f.MAX_PAGE_SIZE
