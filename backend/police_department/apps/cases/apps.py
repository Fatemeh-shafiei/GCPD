from django.apps import AppConfig
import threading
import time

class CasesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.cases'
    
    def ready(self):
        import cases.signals 