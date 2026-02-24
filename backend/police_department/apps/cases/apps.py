from django.apps import AppConfig
import threading
import time
from django.core.management import call_command


class CasesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.cases'
    
    def ready(self):
        """Start background thread when Django starts"""
        if not hasattr(self, '_updater_started'):
            self._updater_started = True
            thread = threading.Thread(target=self.daily_updater, daemon=True)
            thread.start()
    
    def daily_updater(self):
        while True:
            call_command('update_wanted_status')
            time.sleep(86400)  # 24 hours