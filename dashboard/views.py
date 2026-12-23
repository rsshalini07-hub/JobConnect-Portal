
from datetime import datetime, time, timedelta, date

from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import UserProfile
from jobs.models import Job, JobApplication, SavedJob
from recruiters.models import CompanyVerification
from interviews.models import Interview, InterviewRescheduleRequest
from dashboard.models import ActivityLog


# ==========================================
# ADMIN PERMISSION CHECK
# ==========================================

def is_admin_user(user):

    if not user.is_authenticated:
        return False

    try:
        profile = user.profile
    except UserProfile.DoesNotExist:
        profile = None

    return (
        user.is_staff
        or user.is_superuser
        or (profile and profile.role == "admin")
    )


# ==========================================
# ADMIN DASHBOARD
# ==========================================

def admin_dashboard(request):

    if not request.user.is_authenticated:
        return redirect("accounts:login")

    if not is_admin_user(request.user):
        return HttpResponseForbidden(
            "You do not have permission to access this dashboard."
        )

    context = {
        "total_users": User.objects.count(),

        "total_candidates": UserProfile.objects.filter(
            role="candidate"
        ).count(),

        "total_recruiters": UserProfile.objects.filter(
            role="recruiter"
        ).count(),

        "total_jobs": Job.objects.count(),

        "active_jobs": Job.objects.filter(
            is_active=True
        ).count(),

        "inactive_jobs": Job.objects.filter(
            is_active=False
        ).count(),

        "total_applications": JobApplication.objects.count(),

        "total_verifications": CompanyVerification.objects.count(),

        "pending_verifications": CompanyVerification.objects.filter(
            status="Pending"
        ).count(),

        "approved_companies": CompanyVerification.objects.filter(
            status="Approved"
        ).count(),

        "rejected_companies": CompanyVerification.objects.filter(
            status="Rejected"
        ).count(),

        "recent_users": User.objects.order_by(
            "-date_joined"
        )[:6],

        "recent_jobs": Job.objects.order_by(
            "-created_at"
        )[:6],

        "recent_verifications": CompanyVerification.objects.select_related(
            "user"
        ).order_by("-submitted_at")[:6],

        "recent_activities": ActivityLog.objects.select_related(
            "actor"
        ).order_by("-created_at")[:6],
    }

    return render(
        request,
        "dashboard/admin_dashboard.html",
        context
    )


# ==========================================
# ADMIN USER MANAGEMENT
# ==========================================

def admin_users(request):

    if not request.user.is_authenticated:
        return redirect("accounts:login")

    if not is_admin_user(request.user):
        return HttpResponseForbidden(
            "You do not have permission to manage users."
        )

    users = User.objects.select_related(
        "profile"
    ).all().order_by("-date_joined")

    search_query = request.GET.get(
        "q",
        request.GET.get("search", "")
    ).strip()

    role_filter = request.GET.get("role", "all")
    status_filter = request.GET.get("status", "all")

    if search_query:
        users = users.filter(
            Q(username__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(first_name__icontains=search_query)
            | Q(last_name__icontains=search_query)
        )

    if role_filter in ["candidate", "recruiter", "admin"]:
        users = users.filter(
            profile__role=role_filter
        )

    if status_filter == "active":
        users = users.filter(is_active=True)

    elif status_filter == "inactive":
        users = users.filter(is_active=False)

    total_filtered_users = users.count()

    paginator = Paginator(users, 10)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    total_users = User.objects.count()

    active_users = User.objects.filter(
        is_active=True
    ).count()

    inactive_users = User.objects.filter(
        is_active=False
    ).count()

    candidate_count = UserProfile.objects.filter(
        role="candidate"
    ).count()

    recruiter_count = UserProfile.objects.filter(
        role="recruiter"
    ).count()

    context = {
        "page_obj": page_obj,
        "users": page_obj.object_list,

        "search": search_query,
        "search_query": search_query,

        "role_filter": role_filter,
        "status_filter": status_filter,

        "total_filtered_users": total_filtered_users,
        "total_users": total_users,

        "active_count": active_users,
        "active_users": active_users,

        "inactive_count": inactive_users,
        "inactive_users": inactive_users,

        "candidate_count": candidate_count,
        "recruiter_count": recruiter_count,
    }

    return render(
        request,
        "dashboard/admin_users.html",
        context
    )


# ==========================================
# ADMIN USER DETAILS
# ==========================================

def admin_user_detail(request, user_id):

    if not request.user.is_authenticated:
        return redirect("accounts:login")

    if not is_admin_user(request.user):
        return HttpResponseForbidden(
            "You do not have permission to view user details."
        )

    target_user = get_object_or_404(
        User,
        id=user_id
    )

    profile = UserProfile.objects.filter(
        user=target_user
    ).first()

    applications = JobApplication.objects.filter(
        candidate=target_user
    ).select_related(
        "job",
        "job__recruiter"
    ).order_by("-applied_at")

    interviews = Interview.objects.filter(
        application__candidate=target_user
    ).select_related(
        "application",
        "application__job",
        "recruiter"
    ).order_by("-scheduled_at")

    reschedule_requests = InterviewRescheduleRequest.objects.filter(
        candidate=target_user
    ).select_related(
        "interview",
        "interview__application__job"
    ).order_by("-created_at")

    saved_jobs = SavedJob.objects.filter(
        candidate=target_user
    ).select_related(
        "job"
    ).order_by("-saved_at")

    context = {
        "target_user": target_user,
        "profile": profile,

        "applications": applications,
        "interviews": interviews,
        "reschedule_requests": reschedule_requests,
        "saved_jobs": saved_jobs,

        "application_count": applications.count(),
        "interview_count": interviews.count(),
        "saved_job_count": saved_jobs.count(),
        "reschedule_count": reschedule_requests.count(),
    }

    return render(
        request,
        "dashboard/admin_user_detail.html",
        context
    )


# ==========================================
# ACTIVATE / DEACTIVATE USER
# ==========================================

@require_POST
def toggle_user_status(request, user_id):

    if not request.user.is_authenticated:
        return redirect("accounts:login")

    if not is_admin_user(request.user):
        return HttpResponseForbidden(
            "You do not have permission to manage users."
        )

    target_user = get_object_or_404(
        User,
        id=user_id
    )

    if target_user.id == request.user.id:
        messages.error(
            request,
            "You cannot deactivate your own account."
        )
        return redirect("dashboard:admin_users")

    if target_user.is_superuser or target_user.is_staff:
        messages.error(
            request,
            "Staff and superuser accounts cannot be changed here."
        )
        return redirect("dashboard:admin_users")

    target_profile = UserProfile.objects.filter(
        user=target_user
    ).first()

    if target_profile and target_profile.role == "admin":
        messages.error(
            request,
            "Admin accounts cannot be changed here."
        )
        return redirect("dashboard:admin_users")

    target_user.is_active = not target_user.is_active

    target_user.save(
        update_fields=["is_active"]
    )

    status = (
        "activated"
        if target_user.is_active
        else "deactivated"
    )

    ActivityLog.objects.create(
        actor=request.user,
        action="USER_STATUS_CHANGED",
        description=(
            f"Admin {request.user.username} {status} "
            f"the account of {target_user.username}."
        ),
        target_type="User",
        target_id=target_user.id,
        ip_address=request.META.get("REMOTE_ADDR")
    )

    messages.success(
        request,
        f"{target_user.username}'s account has been {status}."
    )

    return redirect("dashboard:admin_users")


# ==========================================
# ADMIN ACTIVITY LOGS
# ==========================================

def admin_activity_logs(request):

    if not request.user.is_authenticated:
        return redirect("accounts:login")

    if not is_admin_user(request.user):
        return HttpResponseForbidden(
            "You do not have permission to view activity logs."
        )

    logs = ActivityLog.objects.select_related(
        "actor"
    ).all()

    # SEARCH

    search_query = request.GET.get("q", "").strip()

    if search_query:
        logs = logs.filter(
            Q(description__icontains=search_query)
            | Q(actor__username__icontains=search_query)
            | Q(target_type__icontains=search_query)
        )

    # ACTION FILTER

    action_filter = request.GET.get("action", "all")

    valid_actions = [
        choice[0]
        for choice in ActivityLog.ACTION_CHOICES
    ]

    if action_filter in valid_actions:
        logs = logs.filter(
            action=action_filter
        )

    # DATE FILTERS

    date_from = request.GET.get("date_from", "")
    date_to = request.GET.get("date_to", "")

    if date_from:
        logs = logs.filter(
            created_at__date__gte=date_from
        )

    if date_to:
        logs = logs.filter(
            created_at__date__lte=date_to
        )

    total_filtered_logs = logs.count()

    paginator = Paginator(logs, 20)

    page_obj = paginator.get_page(
        request.GET.get("page")
    )

    # ACTIVITY STATISTICS

    total_logs = ActivityLog.objects.count()

    today = timezone.localdate()

    start_of_day = timezone.make_aware(
        datetime.combine(today, time.min)
    )

    end_of_day = start_of_day + timedelta(days=1)

    today_logs = ActivityLog.objects.filter(
        created_at__gte=start_of_day,
        created_at__lt=end_of_day
    ).count()

    login_count = ActivityLog.objects.filter(
        action="LOGIN"
    ).count()

    job_events = ActivityLog.objects.filter(
        action__in=[
            "JOB_CREATED",
            "JOB_STATUS_CHANGED"
        ]
    ).count()

    application_events = ActivityLog.objects.filter(
        action__in=[
            "APPLICATION_CREATED",
            "APPLICATION_STATUS_CHANGED"
        ]
    ).count()

    # PRESERVE FILTERS IN PAGINATION

    query_params = request.GET.copy()
    query_params.pop("page", None)

    context = {
        "page_obj": page_obj,
        "logs": page_obj.object_list,

        "search_query": search_query,
        "action_filter": action_filter,
        "date_from": date_from,
        "date_to": date_to,

        "action_choices": ActivityLog.ACTION_CHOICES,

        "total_logs": total_logs,
        "today_logs": today_logs,
        "login_count": login_count,
        "job_events": job_events,
        "application_events": application_events,

        "total_filtered_logs": total_filtered_logs,
        "query_string": query_params.urlencode(),
    }

    return render(
        request,
        "dashboard/admin_activity_logs.html",
        context
    )


# ==========================================
# ADMIN REPORTS & ANALYTICS
# ==========================================

def admin_reports_analytics(request):

    if not request.user.is_authenticated:
        return redirect("accounts:login")

    if not is_admin_user(request.user):
        return HttpResponseForbidden(
            "You do not have permission to view reports."
        )

    # --------------------------------------
    # USER STATISTICS
    # --------------------------------------

    total_users = User.objects.count()

    active_users = User.objects.filter(
        is_active=True
    ).count()

    inactive_users = User.objects.filter(
        is_active=False
    ).count()

    total_candidates = UserProfile.objects.filter(
        role="candidate"
    ).count()

    total_recruiters = UserProfile.objects.filter(
        role="recruiter"
    ).count()

    # --------------------------------------
    # JOB STATISTICS
    # --------------------------------------

    total_jobs = Job.objects.count()

    active_jobs = Job.objects.filter(
        is_active=True
    ).count()

    inactive_jobs = Job.objects.filter(
        is_active=False
    ).count()

    category_statistics = list(
        Job.objects.values("category")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    for item in category_statistics:
        item["category"] = (
            item["category"] or "Uncategorized"
        )

    # --------------------------------------
    # APPLICATION STATISTICS
    # --------------------------------------

    total_applications = JobApplication.objects.count()

    selected_applications = JobApplication.objects.filter(
        status__iexact="Selected"
    ).count()

    rejected_applications = JobApplication.objects.filter(
        status__iexact="Rejected"
    ).count()

    pending_applications = JobApplication.objects.filter(
        status__in=[
            "Applied",
            "Under Review",
            "Shortlisted"
        ]
    ).count()

    application_status_statistics = list(
        JobApplication.objects.values("status")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    # --------------------------------------
    # COMPANY VERIFICATION STATISTICS
    # --------------------------------------

    total_verifications = CompanyVerification.objects.count()

    pending_verifications = CompanyVerification.objects.filter(
        status="Pending"
    ).count()

    approved_companies = CompanyVerification.objects.filter(
        status="Approved"
    ).count()

    rejected_companies = CompanyVerification.objects.filter(
        status="Rejected"
    ).count()

    # --------------------------------------
    # LAST SIX MONTHS REPORT
    # --------------------------------------

    today = timezone.localdate()

    current_month = today.replace(day=1)

    month_starts = []

    for offset in reversed(range(6)):

        month_index = (
            current_month.year * 12
            + current_month.month - 1
            - offset
        )

        year, month_index = divmod(
            month_index,
            12
        )

        month_starts.append(
            date(year, month_index + 1, 1)
        )

    first_month = month_starts[0]

    next_month = (
        current_month.replace(day=28)
        + timedelta(days=4)
    ).replace(day=1)

    # MONTH LABELS

    monthly_labels = [
        month.strftime("%b %Y")
        for month in month_starts
    ]

    # MONTHLY USER REGISTRATION

    user_monthly_data = User.objects.filter(
        date_joined__gte=first_month,
        date_joined__lt=next_month
    ).values_list(
        "date_joined",
        flat=True
    )

    # MONTHLY RECRUITER REGISTRATION

    recruiter_monthly_data = User.objects.filter(
        profile__role="recruiter",
        date_joined__gte=first_month,
        date_joined__lt=next_month
    ).values_list(
        "date_joined",
        flat=True
    )

    # MONTHLY JOB POSTINGS

    job_monthly_data = Job.objects.filter(
        created_at__gte=first_month,
        created_at__lt=next_month
    ).values_list(
        "created_at",
        flat=True
    )

    # MONTHLY APPLICATIONS

    application_monthly_data = JobApplication.objects.filter(
        applied_at__gte=first_month,
        applied_at__lt=next_month
    ).values_list(
        "applied_at",
        flat=True
    )

    # CONVERT QUERY RESULTS INTO MONTHLY ARRAYS

    def build_monthly_values(queryset):

        monthly_totals = {}

        for created_date in queryset:

            if not created_date:
                continue

            if timezone.is_aware(created_date):
                created_date = timezone.localtime(created_date)

            key = created_date.strftime("%Y-%m")

            monthly_totals[key] = monthly_totals.get(key, 0) + 1

        values = []

        for month in month_starts:

            key = month.strftime("%Y-%m")

            values.append(
                monthly_totals.get(key, 0)
            )

        return values

    monthly_user_counts = build_monthly_values(
        user_monthly_data
    )

    monthly_recruiter_counts = build_monthly_values(
        recruiter_monthly_data
    )

    monthly_job_counts = build_monthly_values(
        job_monthly_data
    )

    monthly_application_counts = build_monthly_values(
        application_monthly_data
    )

    # --------------------------------------
    # FINAL CONTEXT
    # --------------------------------------

    context = {

        # User statistics
        "total_users": total_users,
        "active_users": active_users,
        "inactive_users": inactive_users,
        "total_candidates": total_candidates,
        "total_recruiters": total_recruiters,

        # Job statistics
        "total_jobs": total_jobs,
        "active_jobs": active_jobs,
        "inactive_jobs": inactive_jobs,
        "category_statistics": category_statistics,

        # Application statistics
        "total_applications": total_applications,
        "selected_applications": selected_applications,
        "rejected_applications": rejected_applications,
        "pending_applications": pending_applications,
        "application_status_statistics": application_status_statistics,

        # Company verification statistics
        "total_verifications": total_verifications,
        "pending_verifications": pending_verifications,
        "approved_companies": approved_companies,
        "rejected_companies": rejected_companies,

        # Monthly chart data
        "monthly_labels": monthly_labels,
        "monthly_user_counts": monthly_user_counts,
        "monthly_recruiter_counts": monthly_recruiter_counts,
        "monthly_job_counts": monthly_job_counts,
        "monthly_application_counts": monthly_application_counts,
    }

    return render(
        request,
        "dashboard/admin_reports_analytics.html",
        context
    )
