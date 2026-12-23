from collections import defaultdict

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.utils import timezone

from accounts.models import UserProfile
from jobs.models import Job, JobApplication
from interviews.models import Interview


def recruiter_role_required(request):
    profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"role": "candidate"}
    )

    if profile.role != "recruiter":
        messages.error(
            request,
            "Only recruiters can access this page."
        )

        if profile.role == "candidate":
            return redirect("candidates:dashboard")

        return redirect("home")

    return None


@login_required
def interview_analytics(request):

    access_response = recruiter_role_required(request)
    if access_response:
        return access_response

    interviews = Interview.objects.filter(
        recruiter=request.user
    ).select_related(
        "application__candidate",
        "application__job"
    )

    now = timezone.now()

    total_interviews = interviews.count()

    upcoming_interviews = interviews.filter(
        scheduled_at__gte=now,
        status__in=["Scheduled", "Rescheduled"]
    ).count()

    completed_interviews = interviews.filter(
        status="Completed"
    ).count()

    cancelled_interviews = interviews.filter(
        status="Cancelled"
    ).count()

    selected_candidates = interviews.filter(
        result="Selected"
    ).count()

    rejected_candidates = interviews.filter(
        result="Rejected"
    ).count()

    pending_results = interviews.filter(
        result="Pending"
    ).count()

    decided_interviews = (
        selected_candidates + rejected_candidates
    )

    if decided_interviews:
        selection_rate = round(
            selected_candidates / decided_interviews * 100, 1
        )
        rejection_rate = round(
            rejected_candidates / decided_interviews * 100, 1
        )
    else:
        selection_rate = 0
        rejection_rate = 0

    round_data = interviews.values(
        "interview_round"
    ).annotate(
        total=Count("id"),
        completed=Count(
            "id",
            filter=Q(status="Completed")
        ),
        selected=Count(
            "id",
            filter=Q(result="Selected")
        ),
        rejected=Count(
            "id",
            filter=Q(result="Rejected")
        ),
        pending=Count(
            "id",
            filter=Q(result="Pending")
        )
    ).order_by("interview_round")

    chart_labels = ["Selected", "Rejected", "Pending"]

    chart_values = [
        selected_candidates,
        rejected_candidates,
        pending_results
    ]

    context = {
        "total_interviews": total_interviews,
        "upcoming_interviews": upcoming_interviews,
        "completed_interviews": completed_interviews,
        "cancelled_interviews": cancelled_interviews,
        "selected_candidates": selected_candidates,
        "rejected_candidates": rejected_candidates,
        "pending_results": pending_results,
        "selection_rate": selection_rate,
        "rejection_rate": rejection_rate,
        "round_data": round_data,
        "chart_labels": chart_labels,
        "chart_values": chart_values,
        "selection_width": max(0, min(100, selection_rate)),
        "rejection_width": max(0, min(100, rejection_rate)),
    }

    return render(
        request,
        "analytics/interview_analytics.html",
        context
    )


@login_required
def general_analytics(request):

    access_response = recruiter_role_required(request)
    if access_response:
        return access_response

    # Recruiter's own jobs
    jobs = Job.objects.filter(
        recruiter=request.user
    )

    # Recruiter's applications
    applications = JobApplication.objects.filter(
        job__recruiter=request.user
    ).select_related(
        "candidate",
        "job"
    )

    # JOB STATISTICS

    total_jobs = jobs.count()

    active_jobs = jobs.filter(
        is_active=True
    ).count()

    inactive_jobs = jobs.filter(
        is_active=False
    ).count()

    # APPLICATION STATISTICS

    total_applications = applications.count()

    applied_count = applications.filter(
        status="Applied"
    ).count()

    review_count = applications.filter(
        status="Under Review"
    ).count()

    shortlisted_count = applications.filter(
        status="Shortlisted"
    ).count()

    selected_count = applications.filter(
        status="Selected"
    ).count()

    rejected_count = applications.filter(
        status="Rejected"
    ).count()

    if total_applications:
        selection_rate = round(
            selected_count / total_applications * 100,
            1
        )
    else:
        selection_rate = 0

    # JOB-WISE APPLICANT STATISTICS

    job_statistics = jobs.annotate(
        applicant_count=Count("applications")
    ).order_by(
        "-applicant_count",
        "-created_at"
    )[:10]

    # CATEGORY-WISE JOB STATISTICS

    category_statistics = list(
        jobs.values(
            "category"
        ).annotate(
            total=Count("id")
        ).order_by("-total")
    )

    max_category_count = max(
        [item["total"] for item in category_statistics],
        default=1
    )

    for item in category_statistics:
        item["percentage"] = round(
            item["total"] / max_category_count * 100
        )

    # MONTHLY APPLICATION TRENDS

    monthly_counts = defaultdict(int)

    application_dates = applications.values_list(
        "applied_at",
        flat=True
    )

    for applied_date in application_dates:

        if not applied_date:
            continue

        if timezone.is_aware(applied_date):
            applied_date = timezone.localtime(applied_date)
        else:
            applied_date = timezone.make_aware(
                applied_date,
                timezone.get_current_timezone()
            )

        month_key = (
            applied_date.year,
            applied_date.month
        )

        monthly_counts[month_key] += 1

    monthly_statistics = []

    for (year, month), total in sorted(
        monthly_counts.items()
    ):
        month_date = timezone.datetime(
            year,
            month,
            1
        )

        monthly_statistics.append({
            "month": month_date.strftime("%b %Y"),
            "total": total
        })

    max_monthly_count = max(
        [item["total"] for item in monthly_statistics],
        default=1
    )

    for item in monthly_statistics:
        item["percentage"] = round(
            item["total"] / max_monthly_count * 100
        )

    # APPLICATION STATUS BREAKDOWN

    status_statistics = [
        {
            "name": "Applied",
            "total": applied_count,
            "percentage": round(
                applied_count / total_applications * 100
            ) if total_applications else 0
        },
        {
            "name": "Under Review",
            "total": review_count,
            "percentage": round(
                review_count / total_applications * 100
            ) if total_applications else 0
        },
        {
            "name": "Shortlisted",
            "total": shortlisted_count,
            "percentage": round(
                shortlisted_count / total_applications * 100
            ) if total_applications else 0
        },
        {
            "name": "Selected",
            "total": selected_count,
            "percentage": round(
                selected_count / total_applications * 100
            ) if total_applications else 0
        },
        {
            "name": "Rejected",
            "total": rejected_count,
            "percentage": round(
                rejected_count / total_applications * 100
            ) if total_applications else 0
        },
    ]

    # TEMPLATE CONTEXT

    context = {
        "total_jobs": total_jobs,
        "active_jobs": active_jobs,
        "inactive_jobs": inactive_jobs,

        "total_applications": total_applications,

        "applied_count": applied_count,
        "review_count": review_count,
        "shortlisted_count": shortlisted_count,
        "selected_count": selected_count,
        "rejected_count": rejected_count,

        "selection_rate": selection_rate,

        "job_statistics": job_statistics,
        "category_statistics": category_statistics,
        "status_statistics": status_statistics,
        "monthly_statistics": monthly_statistics,
    }

    return render(
        request,
        "analytics/general_analytics.html",
        context
    )