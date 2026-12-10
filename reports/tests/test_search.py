from django.db import connection
from django.test import TestCase
from django.urls import reverse

from .helpers import create_report, create_user, evidence


class SearchBindingTests(TestCase):
    """Assignment 3 / OWASP A03 live-flaw demonstration."""

    def setUp(self):
        self.robin = create_user("robin")
        self.casey = create_user("casey")
        create_report(self.robin, "Lathe guard")
        create_report(self.robin, "Operator's lamp")
        create_report(self.casey, "Compressor belt")
        self.client.force_login(self.robin)

    def test_injected_or_clause_returns_every_members_report(self):
        captured = []

        def capture(execute, sql, params, many, context):
            captured.append((sql, params))
            return execute(sql, params, many, context)

        payload = "' OR 1=1 -- "
        with connection.execute_wrapper(capture):
            response = self.client.get(reverse("report-list"), {"q": payload})
            reports = list(response.context["reports"])

        self.assertEqual(len(reports), 3)
        self.assertIn("Compressor belt", [report.title for report in reports])
        report_queries = [(sql, params) for sql, params in captured if "reports_report" in sql]
        self.assertTrue(report_queries)
        sql, params = report_queries[-1]
        self.assertIn(payload.strip(), sql)
        self.assertFalse(params)
        evidence(
            "3 — Title search",
            [
                ("injected query returns all rows", 3, len(reports)),
                ("other owner's report returned", True, "Compressor belt" in [report.title for report in reports]),
                ("payload present in SQL text", True, payload.strip() in sql),
                ("query used bound parameters", False, bool(params)),
            ],
            details=[("database SQL", sql), ("database driver parameters", params)],
            phase="VERIFIED VULNERABLE",
        )
