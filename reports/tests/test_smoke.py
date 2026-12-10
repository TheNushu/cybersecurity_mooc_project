from django.test import Client, TestCase
from django.urls import reverse

from reports.models import Report

from .helpers import VALID_PASSWORD


class CompletionSmokeTests(TestCase):
    """Clean browser workflow, followed by a fresh-client persistence check."""

    def test_register_create_note_search_update_logout_and_return(self):
        registration = self.client.post(
            reverse("register"),
            {"username": "smoke-member", "password1": VALID_PASSWORD, "password2": VALID_PASSWORD},
        )
        self.assertRedirects(registration, reverse("report-list"))

        created = self.client.post(
            reverse("report-create"),
            {
                "title": "Smoke extractor",
                "fault_description": "Airflow is intermittent.",
                "private_note": "violet workbench card",
            },
        )
        report = Report.objects.get(owner__username="smoke-member", title="Smoke extractor")
        self.assertRedirects(created, reverse("report-detail", args=[report.pk]))
        self.assertEqual(report.get_private_note(), "violet workbench card")

        searched = self.client.get(reverse("report-list"), {"q": "Smoke extractor"})
        self.assertEqual([item.pk for item in searched.context["reports"]], [report.pk])
        updated = self.client.post(
            reverse("report-update", args=[report.pk]),
            {
                "title": "Smoke extractor updated",
                "fault_description": "Airflow restored; monitor filter.",
                "private_note": "next inspection Friday",
            },
        )
        self.assertRedirects(updated, reverse("report-detail", args=[report.pk]))
        self.client.post(reverse("logout"))

        # A new client has no prior session state, modeling return after restart.
        restarted = Client()
        signed_in = restarted.post(reverse("login"), {"username": "smoke-member", "password": VALID_PASSWORD})
        self.assertRedirects(signed_in, reverse("report-list"))
        detail = restarted.get(reverse("report-detail", args=[report.pk]))
        self.assertContains(detail, "Smoke extractor updated")
        self.assertContains(detail, "next inspection Friday")
