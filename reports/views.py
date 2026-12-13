from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .audit import record_report_deletion
from .forms import RegistrationForm, ReportForm, ValidatedRegistrationForm
from .models import Report
from .security import get_owned_report_or_404


def register(request):
    if request.user.is_authenticated:
        return redirect("report-list")
    # --- FIX 4: validate registration through Django's configured validators ---
    # form = ValidatedRegistrationForm(request.POST or None)
    # --- FLAW 4: A07:2021 Identification and Authentication Failures ---
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("report-list")
    return render(request, "registration/register.html", {"form": form})


def _owned_reports(user):
    # --- FIX 1: scope the unfiltered report queryset to the signed-in owner ---
    # return Report.objects.filter(owner=user)
    # --- FLAW 1: A01:2021 Broken Access Control ---
    return Report.objects.all()


@login_required
def report_list(request):
    reports = _owned_reports(request.user)
    query = request.GET.get("q", "").strip()
    if query:
        # --- FIX 3: use owner-scoped ORM search with a bound title parameter ---
        # reports = Report.objects.filter(owner=request.user, title__icontains=query)
        # --- FLAW 3: A03:2021 Injection ---
        # The query is interpolated directly into executable SQL. A payload
        # such as: ' OR 1=1 --  changes the WHERE clause.
        sql = (
            "SELECT * FROM reports_report "
            f"WHERE owner_id = {request.user.pk} AND title LIKE '%{query}%' "
            "ORDER BY updated_at DESC, id ASC"
        )
        reports = Report.objects.raw(sql)
    return render(request, "reports/report_list.html", {"reports": reports, "query": query})


@login_required
def report_detail(request, pk):
    # --- FIX 1: owner-scope detail lookup and return 404 for non-owners ---
    # report = get_owned_report_or_404(request, pk)
    # --- FLAW 1: A01:2021 Broken Access Control ---
    report = get_object_or_404(_owned_reports(request.user), pk=pk)
    note = report.get_private_note()
    return render(request, "reports/report_detail.html", {"report": report, "private_note": note})


@login_required
@require_http_methods(["GET", "POST"])
def report_create(request):
    form = ReportForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        report = form.save(commit=False)
        report.owner = request.user  # The client cannot choose an author.
        report.set_private_note(form.cleaned_data["private_note"])
        report.save()
        return redirect("report-detail", pk=report.pk)
    return render(request, "reports/report_form.html", {"form": form, "heading": "Record equipment fault"})


@login_required
@require_http_methods(["GET", "POST"])
def report_update(request, pk):
    # --- FIX 1: owner-scope update lookup and return 404 for non-owners ---
    # report = get_owned_report_or_404(request, pk)
    # --- FLAW 1: A01:2021 Broken Access Control ---
    report = get_object_or_404(_owned_reports(request.user), pk=pk)
    if request.method == "POST":
        form = ReportForm(request.POST, instance=report)
        if form.is_valid():
            updated = form.save(commit=False)
            updated.set_private_note(form.cleaned_data["private_note"])
            updated.save()
            return redirect("report-detail", pk=report.pk)
    else:
        note = report.get_private_note()
        form = ReportForm(instance=report, initial={"private_note": note})
    return render(request, "reports/report_form.html", {"form": form, "heading": "Update report", "report": report})


@login_required
@require_http_methods(["GET", "POST"])
def report_delete(request, pk):
    # --- FIX 1: owner-scope delete lookup and return 404 for non-owners ---
    # report = get_owned_report_or_404(request, pk)
    # --- FLAW 1: A01:2021 Broken Access Control ---
    report = get_object_or_404(_owned_reports(request.user), pk=pk)
    if request.method == "POST":
        # --- FIX 5: delete the report first, then persist a structured audit event ---
        # report.delete()
        # record_report_deletion(request)
        # --- FLAW 5: A09:2021 Security Logging and Monitoring Failures ---
        report.delete()
        return redirect("report-list")
    return render(request, "reports/report_confirm_delete.html", {"report": report})
