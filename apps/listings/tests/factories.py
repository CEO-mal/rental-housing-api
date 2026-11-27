from decimal import Decimal

from apps.listings.models import Listing
from apps.users.models import User

PASSWORD = 'S3cure-Pass-2026'


def make_user(email: str, role: str = 'tenant') -> User:
    return User.objects.create_user(email=email, password=PASSWORD, name=email.split('@')[0], role=role)


def make_listing(owner: User, **overrides) -> Listing:
    data = {
        'title': 'Bright flat near the park',
        'description': 'Quiet street, balcony, close to U-Bahn.',
        'city': 'Berlin',
        'district': 'Kreuzberg',
        'postal_code': '10999',
        'price': Decimal('80.00'),
        'rooms': Decimal('2.0'),
        'property_type': 'apartment',
    }
    data.update(overrides)
    return Listing.objects.create(owner=owner, **data)
