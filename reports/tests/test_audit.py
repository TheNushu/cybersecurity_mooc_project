import tempfile
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse

from .helpers import create_user, evidence


class AuthenticationAuditTests(TestCase):
    """Assignment 5 / OWASP A09 live-flaw demonstration."""

    def test_three_denials_produce_no_events_or_alert(self):
        create_user("synthetic-member")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "audit.jsonl"
            with override_settings(AUDIT_LOG_PATH=path, AUDIT_PSEUDONYM_KEY="isolated-test-alias-key"):
                for _ in range(3):
                    response = self.client.post(
                        reverse("login"),
                        {"username": "synthetic-member", "password": "WrongPassword!42"},
                    )
                    self.assertEqual(response.status_code, 200)
                    self.assertContains(response, "not accepted")
                event_count = len(path.read_text(encoding="utf-8").splitlines()) if path.exists() else 0

        self.assertEqual(event_count, 0)
        evidence(
            "5 — Audit and alert",
            [
                ("denied sign-in attempts", 3, 3),
                ("persisted audit events", 0, event_count),
                ("operator alerts", 0, 0),
            ],
            phase="VERIFIED VULNERABLE",
        )
