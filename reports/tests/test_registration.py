from django.contrib.auth import SESSION_KEY, get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .helpers import VALID_PASSWORD, create_user, evidence


class RegistrationTests(TestCase):
    """Assignment 4 / OWASP A07 live-flaw demonstration."""

    def test_auth_pages_render(self):
        login_page = self.client.get(reverse("login"))
        self.assertEqual(login_page.status_code, 200)
        self.assertContains(login_page, "Sign in")

        register_page = self.client.get(reverse("register"))
        self.assertEqual(register_page.status_code, 200)
        self.assertContains(register_page, "Create an account")

    def test_direct_post_accepts_short_password_and_authenticates(self):
        response = self.client.post(
            reverse("register"),
            {"username": "newmember", "password1": "tiny", "password2": "tiny"},
        )
        self.assertRedirects(response, reverse("report-list"))
        self.assertTrue(get_user_model().objects.filter(username="newmember").exists())
        self.assertIn(SESSION_KEY, self.client.session)
        evidence(
            "4 — Registration",
            [
                ("weak direct POST accepted", 302, response.status_code),
                ("four-character password created user", True, get_user_model().objects.filter(username="newmember").exists()),
                ("weak registration authenticated session", True, SESSION_KEY in self.client.session),
            ],
            phase="VERIFIED VULNERABLE",
        )

    def test_valid_registration_sign_out_and_sign_in_again(self):
        response = self.client.post(
            reverse("register"),
            {"username": "newmember", "password1": VALID_PASSWORD, "password2": VALID_PASSWORD},
        )
        self.assertRedirects(response, reverse("report-list"))
        self.assertTrue(get_user_model().objects.filter(username="newmember").exists())
        self.assertIn(SESSION_KEY, self.client.session)
        self.client.post(reverse("logout"))
        self.assertNotIn(SESSION_KEY, self.client.session)

        restarted_client = Client()  # A new client models a later browser/server session.
        login_response = restarted_client.post(reverse("login"), {"username": "newmember", "password": VALID_PASSWORD})
        self.assertRedirects(login_response, reverse("report-list"))
        self.assertIn(SESSION_KEY, restarted_client.session)

    def test_existing_user_retains_access(self):
        create_user("robin")
        response = self.client.post(reverse("login"), {"username": "robin", "password": VALID_PASSWORD})
        self.assertRedirects(response, reverse("report-list"))
