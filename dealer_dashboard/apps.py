from django.apps import AppConfig


class DealerDashboardConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dealer_dashboard'
    
    def ready(self):
        from dealer_dashboard import webhook 
