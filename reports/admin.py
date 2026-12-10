from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "updated_at")
    search_fields = ("title",)
    exclude = ("private_note_encrypted",)

    def has_view_permission(self, request, obj=None):
        # Ciphertext is deliberately not exposed through the admin interface.
        return False
