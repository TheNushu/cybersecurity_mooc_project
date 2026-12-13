from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import Report
from .throttling import clear_login_failures, is_login_throttled, record_login_failure_for_throttle


class ValidatedRegistrationForm(UserCreationForm):
    """Defensive registration form enforcing AUTH_PASSWORD_VALIDATORS (used by FIX 4)."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username",)


class ThrottledAuthenticationForm(AuthenticationForm):
    """Deny authentication after five failures for one account in five minutes."""

    def clean(self):
        username = self.data.get("username", "")
        if is_login_throttled(username):
            raise ValidationError(self.error_messages["invalid_login"], code="invalid_login")
        try:
            cleaned_data = super().clean()
        except ValidationError:
            if username and self.data.get("password"):
                record_login_failure_for_throttle(username)
            raise
        clear_login_failures(username)
        return cleaned_data


class RegistrationForm(forms.Form):
    """Intentionally weak registration form for the OWASP teaching demo."""

    username = forms.CharField(max_length=150)
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Password confirmation", widget=forms.PasswordInput)

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("A user with that username already exists.")
        return username

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("password1") != cleaned_data.get("password2"):
            self.add_error("password2", "The two password fields didn't match.")
        # --- FIX 4 (alternative): validate password through Django's configured validators ---
        # if cleaned_data.get("password1") and not self.errors:
        #     validate_password(cleaned_data["password1"], user=User(username=cleaned_data.get("username", "")))
        # --- FLAW 4: A07:2021 Identification and Authentication Failures ---
        # RegistrationForm skips AUTH_PASSWORD_VALIDATORS before saving.
        return cleaned_data

    def save(self):
        return User.objects.create_user(
            username=self.cleaned_data["username"],
            password=self.cleaned_data["password1"],
        )


class ReportForm(forms.ModelForm):
    private_note = forms.CharField(
        label="Private handover note",
        required=False,
        widget=forms.Textarea(attrs={"rows": 5}),
    )

    class Meta:
        model = Report
        fields = ("title", "fault_description")
        widgets = {"fault_description": forms.Textarea(attrs={"rows": 6})}
