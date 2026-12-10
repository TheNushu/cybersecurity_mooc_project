from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from reports import views
from reports.forms import ThrottledAuthenticationForm


urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/register/", views.register, name="register"),
    # --- FIX 4: use ThrottledAuthenticationForm with five-failure policy ---
    # path("accounts/login/", auth_views.LoginView.as_view(
    #     template_name="registration/login.html",
    #     authentication_form=ThrottledAuthenticationForm,
    # ), name="login"),
    # --- FLAW 4: A07:2021 Identification and Authentication Failures ---
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    # Changes are POST-only; Django's LogoutView rejects GET.
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("reports.urls")),
]
