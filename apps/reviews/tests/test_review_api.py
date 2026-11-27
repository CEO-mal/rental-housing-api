from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.bookings.choices import BookingStatus
from apps.bookings.tests.factories import days, make_booking
from apps.listings.tests.factories import make_listing, make_user
from apps.reviews.models import Review

TEXT = 'Great place, very clean and quiet.'


class ReviewTestCase(APITestCase):
    def setUp(self):
        self.landlord = make_user('landlord@example.com', 'landlord')
        self.guest = make_user('guest@example.com', 'tenant')
        self.stranger = make_user('stranger@example.com', 'tenant')
        self.listing = make_listing(self.landlord)
        self.url = reverse('listing-reviews', args=[self.listing.id])

    def stay(self, check_in, check_out, status=BookingStatus.CONFIRMED, tenant=None):
        return make_booking(self.listing, tenant or self.guest, check_in, check_out, status=status)

    def post_review(self, user=None, rating=5, text=TEXT):
        self.client.force_authenticate(user or self.guest)
        return self.client.post(self.url, {'rating': rating, 'text': text})


class CreateReviewTests(ReviewTestCase):
    def test_guest_with_ended_stay_can_review(self):
        booking = self.stay(days(-5), days(-2))
        response = self.post_review(rating=4)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data['rating'], 4)
        self.assertEqual(response.data['author']['id'], self.guest.id)
        self.assertEqual(Review.objects.get().booking, booking)

    def test_check_out_today_counts_as_ended(self):
        self.stay(days(-3), days(0))
        self.assertEqual(self.post_review().status_code, status.HTTP_201_CREATED)

    def test_no_booking_returns_403(self):
        response = self.post_review(user=self.stranger)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data['error']['code'], 'review_not_allowed')

    def test_stay_not_ended_yet(self):
        self.stay(days(-1), days(2))
        self.assertEqual(self.post_review().data['error']['code'], 'review_not_allowed')

    def test_future_stay(self):
        self.stay(days(5), days(7))
        self.assertEqual(self.post_review().status_code, status.HTTP_403_FORBIDDEN)

    def test_not_confirmed_stays_do_not_count(self):
        for booking_status in (BookingStatus.PENDING, BookingStatus.REJECTED, BookingStatus.CANCELLED):
            self.stay(days(-20), days(-18), status=booking_status)
        self.assertEqual(self.post_review().status_code, status.HTTP_403_FORBIDDEN)

    def test_one_review_per_stay(self):
        self.stay(days(-5), days(-2))
        self.post_review()
        response = self.post_review()
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data['error']['code'], 'already_reviewed')

    def test_two_stays_allow_two_reviews(self):
        self.stay(days(-30), days(-25))
        self.stay(days(-5), days(-2))
        self.assertEqual(self.post_review().status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.post_review().status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.post_review().status_code, status.HTTP_409_CONFLICT)

    def test_landlord_cannot_review(self):
        self.assertEqual(self.post_review(user=self.landlord).status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_cannot_review(self):
        self.client.force_authenticate(None)
        response = self.client.post(self.url, {'rating': 5, 'text': TEXT})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_validation(self):
        self.stay(days(-5), days(-2))
        for rating, text in ((0, TEXT), (6, TEXT), (5, 'short')):
            response = self.post_review(rating=rating, text=text)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, (rating, text))

    def test_missing_listing_returns_404(self):
        self.client.force_authenticate(self.guest)
        response = self.client.post(reverse('listing-reviews', args=[99999]), {'rating': 5, 'text': TEXT})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ListReviewsTests(ReviewTestCase):
    def setUp(self):
        super().setUp()
        for tenant, rating in ((self.guest, 5), (self.stranger, 2)):
            booking = self.stay(days(-10), days(-8), tenant=tenant)
            Review.objects.create(listing=self.listing, author=tenant, booking=booking, rating=rating, text=TEXT)

    def test_anyone_can_read_reviews_with_summary(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['reviews_count'], 2)
        self.assertEqual(Decimal(response.data['average_rating']), Decimal('3.50'))
        self.assertEqual(len(response.data['results']), 2)
        self.assertIn('stay', response.data['results'][0])

    def test_ordering_by_rating(self):
        ratings = [r['rating'] for r in self.client.get(self.url, {'ordering': '-rating'}).data['results']]
        self.assertEqual(ratings, [5, 2])
        ratings = [r['rating'] for r in self.client.get(self.url, {'ordering': 'rating'}).data['results']]
        self.assertEqual(ratings, [2, 5])

    def test_invalid_ordering_returns_400(self):
        self.assertEqual(self.client.get(self.url, {'ordering': 'author'}).status_code, status.HTTP_400_BAD_REQUEST)

    def test_listing_without_reviews(self):
        other = make_listing(self.landlord, title='Brand new listing')
        response = self.client.get(reverse('listing-reviews', args=[other.id]))
        self.assertEqual(response.data['reviews_count'], 0)
        self.assertIsNone(response.data['average_rating'])

    def test_reviews_of_hidden_listing_visible_only_to_owner(self):
        self.listing.is_active = False
        self.listing.save()
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_404_NOT_FOUND)
        self.client.force_authenticate(self.landlord)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_200_OK)


class EditReviewTests(ReviewTestCase):
    def setUp(self):
        super().setUp()
        booking = self.stay(days(-10), days(-8))
        self.review = Review.objects.create(listing=self.listing, author=self.guest, booking=booking,
                                            rating=3, text=TEXT)
        self.detail_url = reverse('review-detail', args=[self.review.id])

    def test_author_edits(self):
        self.client.force_authenticate(self.guest)
        response = self.client.patch(self.detail_url, {'rating': 5})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['rating'], 5)
        self.assertEqual(response.data['text'], TEXT)

    def test_other_user_cannot_edit_or_delete(self):
        for user in (self.stranger, self.landlord):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.patch(self.detail_url, {'rating': 1}).status_code, 403)
            self.assertEqual(self.client.delete(self.detail_url).status_code, 403)

    def test_author_deletes_and_can_review_again(self):
        self.client.force_authenticate(self.guest)
        self.assertEqual(self.client.delete(self.detail_url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(self.post_review().status_code, status.HTTP_201_CREATED)
