from django.apps import AppConfig


class CommonConfig(AppConfig):
    """Shared code: base errors, exception handler, management commands. No models."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.common'
