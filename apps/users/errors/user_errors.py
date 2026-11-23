from rest_framework import status

from apps.common.errors import AppError, ConflictError


class EmailAlreadyExistsError(ConflictError):
    default_message = 'A user with this email already exists.'
    code = 'email_exists'


class InvalidCredentialsError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_message = 'Invalid email or password.'
    code = 'invalid_credentials'


class InactiveUserError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    default_message = 'This account is deactivated.'
    code = 'inactive_user'


class InvalidTokenError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'Token is invalid or already used.'
    code = 'invalid_token'
