"""Turns every API error into one JSON format:

    {"error": {"code": "...", "message": "...", "details": {...}}}

`details` is present only for validation errors (field -> list of messages).
"""

from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from apps.common.errors import AppError


def app_exception_handler(exc, context):
    if isinstance(exc, AppError):
        return Response(
            {'error': {'code': exc.code, 'message': exc.message}},
            status=exc.status_code,
        )

    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # unexpected exception -> Django returns 500

    if isinstance(exc, exceptions.ValidationError):
        error = {'code': 'validation_error', 'message': 'Invalid data.', 'details': response.data}
    else:
        error = {
            'code': getattr(exc, 'default_code', 'error'),
            'message': response.data.get('detail', str(exc)) if isinstance(response.data, dict) else str(exc),
        }

    response.data = {'error': error}
    return response
