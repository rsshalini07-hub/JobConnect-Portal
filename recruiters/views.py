from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.utils import timezone

from accounts.models import UserProfile
from jobs.models import Job, JobApplication
from interviews.models import Interview

from .models import CompanyVerification
from .forms import CompanyVerificationForm


@login_required
def recruiter_dashboard(request):

    profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"role": "candidate"}
    )

    if profile.role != "recruiter":

        if profile.role == "candidate":
            return redirect("candidates:dashboard")

        return redirect("home")

    recruiter_jobs = Job.objects.filter(
        recruiter=request.user
    )

    total_jobs = recruiter_jobs.count()

    active_jobs = recruiter_jobs.filter(
        is_active=True
    ).count()

    applications = JobApplication.objects.filter(
        job__recruiter=request.user
    )

    total_applicants = applications.count()

    pending_applications = applications.filter(
        status__in=["Applied", "Under Review"]
    ).count()

    interviews = Interview.objects.filter(
        recruiter=request.user
    )

    scheduled_interviews = interviews.filter(
        status__in=["Scheduled", "Rescheduled"],
        scheduled_at__gte=timezone.now()
    ).count()

    recent_jobs = recruiter_jobs.prefetch_related(
        "applications"
    )[:5]

    verification = CompanyVerification.objects.filter(
        user=request.user
    ).first()

    context = {
        "profile": profile,
        "total_jobs": total_jobs,
        "active_jobs": active_jobs,
        "total_applicants": total_applicants,
        "pending_applications": pending_applications,
        "scheduled_interviews": scheduled_interviews,
        "recent_jobs": recent_jobs,
        "verification": verification,
    }

    return render(
        request,
        "recruiters/dashboard.html",
        context
    )


@login_required
def company_verification(request):

    profile = UserProfile.objects.filter(
        user=request.user
    ).first()

    if not profile or profile.role != "recruiter":
        messages.error(
            request,
            "Only recruiter accounts can access company verification."
        )
        return redirect("home")

    verification = CompanyVerification.objects.filter(
        user=request.user
    ).first()

    if request.method == "POST":

        if verification and verification.status == "Approved":
            messages.info(
                request,
                "Your company is already verified."
            )
            return redirect("recruiters:company_verification")

        form = CompanyVerificationForm(
            request.POST,
            request.FILES,
            instance=verification
        )

        if form.is_valid():

            verification = form.save(commit=False)
            verification.user = request.user
            verification.status = "Pending"
            verification.admin_remarks = ""
            verification.reviewed_by = None
            verification.reviewed_at = None
            verification.save()

            messages.success(
                request,
                "Company verification submitted successfully. Awaiting admin approval."
            )

            return redirect("recruiters:company_verification")

    else:
        form = CompanyVerificationForm(
            instance=verification
        )

    return render(
        request,
        "recruiters/company_verification.html",
        {
            "form": form,
            "verification": verification,
        }
    )