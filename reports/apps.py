from django.apps import AppConfig


class ReportsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "reports"

    def ready(self):
        # --- FIX 5: register persistent authentication audit receiver ---
        # from . import signals  # noqa: F401
        # --- FLAW 5: A09:2021 Security Logging and Monitoring Failures ---
        # The receiver is not registered, so failed sign-ins leave no audit trail.
        pass
