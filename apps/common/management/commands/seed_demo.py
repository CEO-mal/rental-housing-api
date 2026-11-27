"""Fills the database with realistic demo data for presentations and manual testing.

    python manage.py seed_demo            # create demo data (skips if it already exists)
    python manage.py seed_demo --reset    # delete demo data and create it again

All demo users have emails @demo.example.com, so demo data can be removed
without touching real users. Data is generated with a fixed random seed:
every run produces the same set.
"""

import random
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from decouple import config
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.analytics.models import ListingView, SearchQuery
from apps.bookings.choices import BookingStatus
from apps.bookings.models import Booking
from apps.listings.models import Listing
from apps.reviews.models import Review
from apps.users.choices import UserRole
from apps.users.models import User

DEMO_DOMAIN = 'demo.example.com'
DEFAULT_PASSWORD = 'DemoPass-2026'
SEED = 42

LANDLORDS = [('Katrin Weber', 'katrin'), ('Thomas Fischer', 'thomas'), ('Aylin Demir', 'aylin')]
TENANTS = [('Anna Schmidt', 'anna'), ('Lukas Becker', 'lukas'), ('Sofia Rossi', 'sofia'), ('Jonas Wagner', 'jonas')]

# title, description, city, district, postal code, price per night, rooms, type
LISTINGS = [
    ('Altbau apartment with balcony', 'High ceilings, wooden floors, quiet courtyard. 5 min to U-Bahn.',
     'Berlin', 'Prenzlauer Berg', '10435', '95.00', '2.5', 'apartment'),
    ('Modern studio near Alexanderplatz', 'Compact studio with kitchenette, fast Wi-Fi, ideal for business trips.',
     'Berlin', 'Mitte', '10178', '70.00', '1.0', 'studio'),
    ('Loft by the canal', 'Open-plan loft in a former factory, big windows, bikes included.',
     'Berlin', 'Kreuzberg', '10997', '140.00', '2.0', 'loft'),
    ('Cozy room in a shared flat', 'Private room in a friendly flat share, shared kitchen and bathroom.',
     'Berlin', 'Neukoelln', '12043', '35.00', '1.0', 'room'),
    ('Family house with garden', 'Detached house with a big garden, garage and playground nearby.',
     'Munich', 'Pasing', '81241', '210.00', '5.0', 'house'),
    ('Bright flat near the English Garden', 'Sunny two-room flat, walking distance to the park and university.',
     'Munich', 'Schwabing', '80802', '130.00', '2.0', 'apartment'),
    ('Studio close to Marienplatz', 'Small but stylish studio in the old town, perfect for city breaks.',
     'Munich', 'Altstadt', '80331', '110.00', '1.0', 'studio'),
    ('Harbour view apartment', 'Third floor with a view of the Elbe, balcony and dishwasher.',
     'Hamburg', 'Altona', '22765', '120.00', '3.0', 'apartment'),
    ('Townhouse in Eppendorf', 'Classic townhouse on a quiet street, fireplace, small garden.',
     'Hamburg', 'Eppendorf', '20249', '180.00', '4.5', 'house'),
    ('Student room near the university', 'Furnished room with desk, shared kitchen, all bills included.',
     'Hamburg', 'Rotherbaum', '20146', '40.00', '1.0', 'room'),
    ('Apartment with cathedral view', 'Two rooms in the city centre, view of the Cologne Cathedral.',
     'Cologne', 'Altstadt-Nord', '50667', '105.00', '2.0', 'apartment'),
    ('Loft in the Belgian Quarter', 'Designer loft surrounded by cafes and bars, rooftop terrace.',
     'Cologne', 'Neustadt-Nord', '50672', '150.00', '2.5', 'loft'),
    ('Business studio near the trade fair', 'Studio with workspace and parking, 10 min to Messe Frankfurt.',
     'Frankfurt', 'Bockenheim', '60487', '85.00', '1.5', 'studio'),
    ('Skyline apartment', 'Modern apartment on the 15th floor with a view of the skyline.',
     'Frankfurt', 'Sachsenhausen', '60594', '160.00', '3.0', 'apartment'),
    ('Altbau flat in Plagwitz', 'Renovated flat in a creative neighbourhood near the canals.',
     'Leipzig', 'Plagwitz', '04229', '55.00', '2.5', 'apartment'),
    ('Garden house by the lake', 'Small house with terrace, five minutes from the Cospudener lake.',
     'Leipzig', 'Markkleeberg', '04416', '90.00', '3.0', 'house'),
    ('Baroque old town apartment', 'Elegant flat next to the Frauenkirche, antique furniture.',
     'Dresden', 'Innere Altstadt', '01067', '100.00', '2.0', 'apartment'),
    ('Quiet room with river view', 'Room in a villa on the Elbe slopes, breakfast on request.',
     'Dresden', 'Loschwitz', '01326', '45.00', '1.0', 'room'),
    ('Hillside house with vineyard view', 'House on the hills with a panoramic terrace over the vineyards.',
     'Stuttgart', 'Degerloch', '70597', '170.00', '4.0', 'house'),
    ('Studio near the main station', 'Practical studio, ideal for short stays, self check-in.',
     'Stuttgart', 'Mitte', '70173', '65.00', '1.0', 'studio'),
]
INACTIVE_TITLES = {'Townhouse in Eppendorf', 'Quiet room with river view'}

# Non-overlapping stay slots relative to today: (check-in offset, check-out offset, status)
STAY_SLOTS = [
    (-120, -115, BookingStatus.CONFIRMED),
    (-90, -86, BookingStatus.CONFIRMED),
    (-60, -55, BookingStatus.CONFIRMED),
    (-30, -27, BookingStatus.CONFIRMED),
    (-2, 3, BookingStatus.CONFIRMED),      # current stay
    (10, 14, BookingStatus.PENDING),       # waiting for the landlord
    (30, 35, BookingStatus.CONFIRMED),
    (50, 53, BookingStatus.CANCELLED),     # final statuses do not block dates
    (50, 53, BookingStatus.REJECTED),
]

REVIEWS = [
    (5, 'Wonderful stay! Everything was spotless and the host was very helpful.'),
    (5, 'Exactly like in the photos, great location. Would book again.'),
    (4, 'Very nice place, only the Wi-Fi was a bit slow in the evenings.'),
    (4, 'Comfortable and quiet, check-in was easy. Recommended.'),
    (3, 'Good location, but the apartment needs some renovation.'),
    (3, 'Okay for a short stay, the street can be noisy at night.'),
    (2, 'The heating did not work properly and the host answered late.'),
]

SEARCH_KEYWORDS = [
    ('balcony', 14), ('berlin', 12), ('garden', 9), ('altbau', 7), ('studio', 6),
    ('near u-bahn', 5), ('quiet', 4), ('loft', 3), ('wifi', 3), ('parking', 2),
]


class Command(BaseCommand):
    help = 'Creates demo users, listings, bookings, reviews, views and search history.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Delete existing demo data first.')
        parser.add_argument(
            '--password',
            default=config('DEMO_PASSWORD', default=DEFAULT_PASSWORD),
            help='Password for all demo users (default: DEMO_PASSWORD env or a built-in demo value).',
        )

    def handle(self, *args, **options):
        demo_users = User.objects.filter(email__endswith=f'@{DEMO_DOMAIN}')

        if demo_users.exists():
            if not options['reset']:
                self.stdout.write(self.style.WARNING('Demo data already exists. Use --reset to recreate it.'))
                return
            deleted = demo_users.count()
            demo_users.delete()  # CASCADE removes their listings, bookings, reviews, views, searches
            self.stdout.write(f'Deleted {deleted} demo users and all their data.')

        self.rng = random.Random(SEED)
        self.today = timezone.localdate()
        self.now = timezone.now()

        with transaction.atomic():
            landlords = self._create_users(LANDLORDS, UserRole.LANDLORD, options['password'])
            tenants = self._create_users(TENANTS, UserRole.TENANT, options['password'])
            listings = self._create_listings(landlords)
            bookings = self._create_bookings(listings, tenants)
            reviews = self._create_reviews(bookings)
            views = self._create_views(listings, tenants)
            searches = self._create_searches(tenants)

        self.stdout.write(self.style.SUCCESS(
            f'Created {len(landlords)} landlords, {len(tenants)} tenants, {len(listings)} listings, '
            f'{len(bookings)} bookings, {len(reviews)} reviews, {views} views, {searches} searches.'
        ))
        self.stdout.write(f'Log in as e.g. katrin@{DEMO_DOMAIN} (landlord) or anna@{DEMO_DOMAIN} (tenant).')

    # --- Steps ----------------------------------------------------------------

    @staticmethod
    def _create_users(people, role, password):
        return [
            User.objects.create_user(email=f'{login}@{DEMO_DOMAIN}', password=password, name=name, role=role)
            for name, login in people
        ]

    def _create_listings(self, landlords):
        listings = []
        for index, (title, description, city, district, postal, price, rooms, kind) in enumerate(LISTINGS):
            listing = Listing.objects.create(
                owner=landlords[index % len(landlords)],
                title=title, description=description,
                city=city, district=district, postal_code=postal,
                price=Decimal(price), rooms=Decimal(rooms), property_type=kind,
                is_active=title not in INACTIVE_TITLES,
            )
            # Spread creation dates over the last 6 months, so sorting by date is visible.
            created = self.now - timedelta(days=150 - index * 7, hours=self.rng.randint(0, 23))
            Listing.objects.filter(pk=listing.pk).update(created_at=created)
            listings.append(listing)
        return listings

    def _create_bookings(self, listings, tenants):
        bookings = []
        for listing in listings:
            if not listing.is_active:
                continue
            for check_in_offset, check_out_offset, status in STAY_SLOTS:
                if self.rng.random() > 0.6:
                    continue
                check_in = self.today + timedelta(days=check_in_offset)
                check_out = self.today + timedelta(days=check_out_offset)
                nights = (check_out - check_in).days
                booking = Booking.objects.create(
                    listing=listing, tenant=self.rng.choice(tenants),
                    check_in=check_in, check_out=check_out,
                    price_per_night=listing.price, total_price=listing.price * nights,
                    status=status,
                )
                Booking.objects.filter(pk=booking.pk).update(created_at=self._at(check_in - timedelta(days=14)))
                bookings.append(booking)
        return bookings

    def _create_reviews(self, bookings):
        reviews = []
        for booking in bookings:
            ended = booking.status == BookingStatus.CONFIRMED and booking.check_out <= self.today
            if not ended or self.rng.random() > 0.8:
                continue
            rating, text = self.rng.choice(REVIEWS)
            review = Review.objects.create(
                listing=booking.listing, author=booking.tenant, booking=booking, rating=rating, text=text,
            )
            Review.objects.filter(pk=review.pk).update(created_at=self._at(booking.check_out + timedelta(days=1)))
            reviews.append(review)
        return reviews

    def _create_views(self, listings, tenants) -> int:
        views_by_day = defaultdict(list)
        for listing in listings:
            for _ in range(self.rng.randint(0, 60)):
                user = self.rng.choice([None, None, *tenants])  # about half anonymous
                views_by_day[self.rng.randint(0, 59)].append(ListingView(listing=listing, user=user))
        return self._bulk_create_spread(ListingView, 'viewed_at', views_by_day)

    def _create_searches(self, tenants) -> int:
        # Demo searches always belong to a demo tenant, so --reset removes them via CASCADE.
        searches_by_day = defaultdict(list)
        for keyword, times in SEARCH_KEYWORDS:
            for _ in range(times):
                search = SearchQuery(keyword=keyword, user=self.rng.choice(tenants))
                searches_by_day[self.rng.randint(0, 29)].append(search)
        return self._bulk_create_spread(SearchQuery, 'created_at', searches_by_day)

    # --- Helpers --------------------------------------------------------------

    def _bulk_create_spread(self, model, date_field: str, objects_by_day: dict) -> int:
        """bulk_create each group, then move it to its day in the past.

        auto_now_add always writes 'now', and MySQL does not return ids from bulk_create,
        so the fresh rows are found by "date >= moment before insert". Rows of earlier groups
        are already moved to the past and are not matched again.
        """
        total = 0
        for days_ago, objects in objects_by_day.items():
            inserted_after = timezone.now()
            model.objects.bulk_create(objects)
            model.objects.filter(**{f'{date_field}__gte': inserted_after}).update(
                **{date_field: self.now - timedelta(days=days_ago, hours=self.rng.randint(0, 12))}
            )
            total += len(objects)
        return total

    @staticmethod
    def _at(day: date) -> datetime:
        """Midday of the given date as an aware datetime."""
        return timezone.make_aware(datetime.combine(day, time(12, 0)))
