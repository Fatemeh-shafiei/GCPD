from django.apps import AppConfig


class BoardConfig(AppConfig):
    name = 'apps.board'
    def ready(self):
        import apps.board.signals

