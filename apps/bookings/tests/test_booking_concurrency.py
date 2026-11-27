"""Two tenants book the same dates at the same moment: exactly one must win.

Runs only on MySQL: SQLite has no row locks (select_for_update is a no-op there).
"""

import threading
import unittest

from django.db import connection, connections
from django.test import TransactionTestCase

from apps.bookings.errors import DatesUnavailableError
from apps.bookings.models import Booking
from apps.bookings.services import BookingService
from apps.bookings.tests.factories import days
from apps.listings.tests.factories import make_listing, make_user


@unittest.skipUnless(connection.vendor == 'mysql', 'Row locking needs MySQL.')
class ConcurrentBookingTests(TransactionTestCase):
    def test_only_one_of_parallel_bookings_succeeds(self):
        landlord = make_user('landlord@example.com', 'landlord')
        listing = make_listing(landlord)
        tenants = [make_user(f'tenant{i}@example.com') for i in range(5)]

        barrier = threading.Barrier(len(tenants))
        results = []

        def book(tenant):
            try:
                barrier.wait()
                BookingService().create(tenant, listing.id, days(10), days(12))
                results.append('ok')
            except DatesUnavailableError:
                results.append('conflict')
            finally:
                connections.close_all()

        threads = [threading.Thread(target=book, args=(t,)) for t in tenants]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(results.count('ok'), 1, results)
        self.assertEqual(results.count('conflict'), len(tenants) - 1, results)
        self.assertEqual(Booking.objects.filter(listing=listing).count(), 1)
