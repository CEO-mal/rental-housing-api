from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.users.choices import UserRole
from apps.users.constants.user_constants import NAME_MAX_LENGTH


class RegisterDTO(serializers.Serializer):
    name = serializers.CharField(max_length=NAME_MAX_LENGTH)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    role = serializers.ChoiceField(choices=UserRole.choices, default=UserRole.TENANT)

    def validate_email(self, value: str) -> str:
        return value.lower()

    def validate(self, attrs):
        validate_password(attrs['password'])
        return attrs


class LoginDTO(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value: str) -> str:
        return value.lower()


class LogoutDTO(serializers.Serializer):
    refresh = serializers.CharField()


class TokenPairDTO(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
