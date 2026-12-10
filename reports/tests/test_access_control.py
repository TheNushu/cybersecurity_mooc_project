from django.test import Client, TestCase
from django.urls import reverse

from reports.models import Report

from .helpers import create_report, create_user, evidence


class OwnerIsolationTests(TestCase):
    """Assignment 1 / OWASP A01 live-flaw demonstration."""

    def setUp(self):
        self.robin = create_user("robin")
        self.casey = create_user("casey")
        self.robin_report = create_report(self.robin, "Lathe guard", "violet workbench card")
        self.casey_report = create_report(self.casey, "Compressor belt", "casey only")

    def test_non_owner_can_read_and_overwrite_report(self):
        self.client.force_login(self.casey)
        detail_response = self.client.get(reverse("report-detail", args=[self.robin_report.pk]))
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "violet workbench card")

        overwrite_response = self.client.post(
            reverse("report-update", args=[self.robin_report.pk]),
            {"title": "Casey was here", "fault_description": "Unauthorized change.", "private_note": "overwritten"},
        )
        self.assertRedirects(overwrite_response, reverse("report-detail", args=[self.robin_report.pk]))
        stored = Report.objects.get(pk=self.robin_report.pk)
        self.assertEqual(stored.owner, self.robin)
        self.assertEqual(stored.title, "Casey was here")
        self.assertEqual(stored.get_private_note(), "overwritten")
        evidence(
            "1 — Report ownership",
            [
                ("non-owner detail status exposes report", 200, detail_response.status_code),
                ("non-owner update accepted", 302, overwrite_response.status_code),
                ("owner remains Robin", self.robin.pk, stored.owner_id),
                ("non-owner overwrite persisted", "Casey was here", stored.title),
            ],
            phase="VERIFIED VULNERABLE",
        )

    def test_list_and_delete_are_not_owner_scoped(self):
        self.client.force_login(self.robin)
        list_response = self.client.get(reverse("report-list"))
        self.assertContains(list_response, "Lathe guard")
        self.assertContains(list_response, "Compressor belt")
        self.assertEqual(self.client.get(reverse("report-delete", args=[self.casey_report.pk])).status_code, 200)
        self.assertRedirects(
            self.client.post(reverse("report-delete", args=[self.casey_report.pk])),
            reverse("report-list"),
        )
        self.assertFalse(Report.objects.filter(pk=self.casey_report.pk).exists())

    def test_anonymous_access_requires_sign_in(self):
        anonymous = Client()
        for url in (
            reverse("report-list"),
            reverse("report-create"),
            reverse("report-detail", args=[self.robin_report.pk]),
            reverse("report-update", args=[self.robin_report.pk]),
            reverse("report-delete", args=[self.robin_report.pk]),
        ):
            response = anonymous.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("login"), response.url)

    def test_changes_require_csrf_and_logout_is_post_only(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.robin)
        response = csrf_client.post(
            reverse("report-create"),
            {"title": "No token", "fault_description": "No token", "private_note": "No token"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(csrf_client.get(reverse("logout")).status_code, 405)
