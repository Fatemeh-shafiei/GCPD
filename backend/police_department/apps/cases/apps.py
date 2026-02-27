from django.apps import AppConfig
import threading
import time

class CasesConfig(AppConfig):
    name = 'apps.cases'
    def ready(self):
        import apps.cases.signals
