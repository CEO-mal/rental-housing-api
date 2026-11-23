"""Base domain errors. Every app inherits its own errors from these classes."""

from rest_framework import status


class AppError(Exception):
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'Application error.'
    code = 'app_error'

    def __init__(self, message: str | None = None):
        self.message = message or self.default_message
        super().__init__(self.message)


class ValidationAppError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'Invalid data.'
    code = 'validation_error'


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = 'Object not found.'
    code = 'not_found'


class PermissionDeniedError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    default_message = 'You do not have permission to perform this action.'
    code = 'permission_denied'


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    default_message = 'Conflict with the current state of the resource.'
    code = 'conflict'
