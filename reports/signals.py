import uuid

from django.contrib.auth.signals import user_login_failed
from django.dispatch import receiver

from .audit import record_login_failure


@receiver(user_login_failed, dispatch_uid="reports.audit_login_failure")
def audit_login_failure(sender, credentials, request, **kwargs):
    # Assignment 5 / OWASP A09: credentials are never serialized or logged.
    username = credentials.get("username", "") if credentials else ""
    request_id = getattr(request, "request_id", None) or str(uuid.uuid4())
    record_login_failure(username=username, request_id=request_id)
