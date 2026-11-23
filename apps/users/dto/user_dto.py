from rest_framework import serializers

from apps.users.models import User


class UserDTO(serializers.ModelSerializer):
    """Output representation of a user."""

    class Meta:
        model = User
        fields = ('id', 'email', 'name', 'role', 'date_joined')
        read_only_fields = fields
