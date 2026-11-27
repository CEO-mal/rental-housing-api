from django.contrib import admin

from apps.analytics.models import ListingView, SearchQuery


@admin.register(SearchQuery)
class SearchQueryAdmin(admin.ModelAdmin):
    list_display = ('id', 'keyword', 'user', 'created_at')
    search_fields = ('keyword',)
    raw_id_fields = ('user',)


@admin.register(ListingView)
class ListingViewAdmin(admin.ModelAdmin):
    list_display = ('id', 'listing', 'user', 'viewed_at')
    raw_id_fields = ('listing', 'user')
