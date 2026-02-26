from django.apps import AppConfig


class InterrogationsConfig(AppConfig):
    name = 'apps.interrogations'

    def ready(self):
        from . import signals  # noqa: F401
