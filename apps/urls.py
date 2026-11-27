"""Main API router: every app is connected here."""

from django.urls import include, path

urlpatterns = [
    path('auth/', include('apps.users.urls')),
    path('listings/', include('apps.listings.urls')),
]
