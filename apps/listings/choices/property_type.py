from django.db import models


class PropertyType(models.TextChoices):
    APARTMENT = 'apartment', 'Apartment'
    HOUSE = 'house', 'House'
    STUDIO = 'studio', 'Studio'
    ROOM = 'room', 'Room'
    LOFT = 'loft', 'Loft'
