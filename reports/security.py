"""Owner-policy helper used by the commented A01/A09 corrections."""
from django.http import Http404

from .audit import record_access_denial
from .models import Report


def get_owned_report_or_404(request, pk):
    try:
        return Report.objects.get(owner=request.user, pk=pk)
    except Report.DoesNotExist:
        # --- FIX 5: persist a structured access-denial audit event ---
        # record_access_denial(request)
        # --- FLAW 5: A09:2021 Security Logging and Monitoring Failures ---
        raise Http404("No report matches the requested identifier.") from None
