from decimal import Decimal

# --- Model limits
TITLE_MIN_LENGTH = 5
TITLE_MAX_LENGTH = 200
DESCRIPTION_MAX_LENGTH = 5000
CITY_MAX_LENGTH = 100
DISTRICT_MAX_LENGTH = 100
POSTAL_CODE_REGEX = r'^\d{5}$'          # German postal codes: 5 digits

PRICE_MAX_DIGITS = 10
PRICE_DECIMAL_PLACES = 2
PRICE_MIN = Decimal('1.00')
PRICE_MAX = Decimal('100000.00')

# Rooms are decimal: in Germany "2,5 Zimmer" is a normal listing.
ROOMS_MAX_DIGITS = 3
ROOMS_DECIMAL_PLACES = 1
ROOMS_MIN = Decimal('0.5')
ROOMS_MAX = Decimal('50.0')
