# Query parameter names
SEARCH = 'search'
LOCATION = 'location'
PRICE_MIN = 'price_min'
PRICE_MAX = 'price_max'
ROOMS_MIN = 'rooms_min'
ROOMS_MAX = 'rooms_max'
PROPERTY_TYPE = 'property_type'
ORDERING = 'ordering'

# Allowed ordering values -> ORM order_by expressions
ORDERING_MAP = {
    'price': ('price', '-created_at'),
    '-price': ('-price', '-created_at'),
    'created_at': ('created_at',),
    '-created_at': ('-created_at',),
    # Popularity
    '-views_count': ('-views_count', '-created_at'),
    '-reviews_count': ('-reviews_count', '-created_at'),
}
DEFAULT_ORDERING = '-created_at'

# Pagination
PAGE_SIZE_QUERY_PARAM = 'page_size'
DEFAULT_PAGE_SIZE = 10
MAX_PAGE_SIZE = 50
