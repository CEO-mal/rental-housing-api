"""Turns domain errors (AppError) into consistent JSON responses."""

from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from apps.common.errors import AppError


def app_exception_handler(exc, context):
    if isinstance(exc, AppError):
        return Response(
            {'error': {'code': exc.code, 'message': exc.message}},
            status=exc.status_code,
        )
    return drf_exception_handler(exc, context)
