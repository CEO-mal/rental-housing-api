from django.contrib import admin

from apps.bookings.models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'listing', 'tenant', 'check_in', 'check_out', 'total_price', 'status', 'created_at')
    list_filter = ('status',)
    raw_id_fields = ('listing', 'tenant')
    date_hierarchy = 'check_in'
