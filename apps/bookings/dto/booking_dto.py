from django.utils import timezone
from rest_framework import serializers

from apps.bookings.choices import BookingScope, BookingStatus
from apps.bookings.models import Booking


class BookingListingShortDTO(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField()
    city = serializers.CharField()


class BookingTenantShortDTO(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class BookingDTO(serializers.ModelSerializer):
    """Output representation of a booking."""

    listing = BookingListingShortDTO(read_only=True)
    tenant = BookingTenantShortDTO(read_only=True)
    nights = serializers.IntegerField(read_only=True)
    is_completed = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = (
            'id', 'listing', 'tenant', 'check_in', 'check_out', 'nights',
            'price_per_night', 'total_price', 'status', 'is_completed',
            'created_at', 'updated_at',
        )
        read_only_fields = fields

    def get_is_completed(self, booking: Booking) -> bool:
        return booking.status == BookingStatus.CONFIRMED and booking.check_out < timezone.localdate()


class BookingCreateDTO(serializers.Serializer):
    listing_id = serializers.IntegerField(min_value=1)
    check_in = serializers.DateField()
    check_out = serializers.DateField()

    def validate(self, attrs):
        if attrs['check_out'] <= attrs['check_in']:
            raise serializers.ValidationError({'check_out': 'Check-out must be after check-in.'})
        return attrs


class BookingQueryDTO(serializers.Serializer):
    scope = serializers.ChoiceField(choices=BookingScope.choices, required=False, default=BookingScope.ALL)


class OwnerBookingQueryDTO(BookingQueryDTO):
    status = serializers.ChoiceField(choices=BookingStatus.choices, required=False)
    listing_id = serializers.IntegerField(required=False, min_value=1)
