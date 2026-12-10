from django.db import connection
from django.test import TestCase
from django.urls import reverse

from .helpers import create_report, create_user, evidence


class ConfidentialNoteTests(TestCase):
    """Assignment 2 / OWASP A02 live-flaw demonstration."""

    def setUp(self):
        self.robin = create_user("robin")

    def test_private_note_is_readable_as_plaintext_at_rest(self):
        marker = "violet workbench card"
        report = create_report(self.robin, "Lathe guard", marker)

        columns = {column.name for column in connection.introspection.get_table_description(connection.cursor(), "reports_report")}
        self.assertIn("private_note", columns)
        self.assertNotIn("private_note_encrypted", columns)
        with connection.cursor() as cursor:
            cursor.execute("SELECT private_note FROM reports_report WHERE id = %s", [report.pk])
            stored = cursor.fetchone()[0]
        self.assertEqual(stored, marker)
        self.assertEqual(report.get_private_note(), marker)

        self.client.force_login(self.robin)
        response = self.client.get(reverse("report-detail", args=[report.pk]))
        self.assertContains(response, marker)
        evidence(
            "2 — Confidential note at rest",
            [
                ("plaintext column exists", True, "private_note" in columns),
                ("marker readable directly from SQLite", marker, stored),
                ("application reads same note", marker, report.get_private_note()),
            ],
            details=[
                ("SQLite note columns", sorted(column for column in columns if "note" in column)),
                ("Lathe guard row ID", report.pk),
                ("Lathe guard stored value", stored),
            ],
            phase="VERIFIED VULNERABLE",
        )
