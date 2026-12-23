import os
import re
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Q
from django.http import HttpResponseForbidden, FileResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import Job, SavedJob, JobApplication
from .forms import JobForm, JobApplicationForm

from resumes.models import Resume
from notifications.services import create_notification

from recruiters.models import CompanyVerification


# --------------------------------------------------
# COMPANY VERIFICATION CHECK
# --------------------------------------------------

def has_approved_company(user):

    # Staff/admin users retain their access.
    if user.is_staff:
        return True

    try:
        verification = user.company_verification
        return verification.status == "Approved"

    except CompanyVerification.DoesNotExist:
        return False


def require_company_approval(request):

    if not has_approved_company(request.user):

        messages.warning(
            request,
            "Your company verification is not approved yet. "
            "Please submit your company details and wait for admin approval."
        )

        return redirect("recruiters:company_verification")

    # IMPORTANT: Approved users should continue normally.
    return None


# --------------------------------------------------
# SALARY PARSER
# --------------------------------------------------

def parse_salary(salary_text):

    if not salary_text:
        return None

    text = str(salary_text).lower().replace(",", "").strip()
    numbers = re.findall(r"\d+(?:\.\d+)?", text)

    if not numbers:
        return None

    try:
        values = [Decimal(number) for number in numbers]

        if not all(value.is_finite() and value >= 0 for value in values):
            return None

    except InvalidOperation:
        return None

    is_annual = any(
        word in text
        for word in [
            "lpa", "lakh", "lakhs", "lac", "lacs",
            "crore", "crores", "annual", "yearly",
            "per annum", "per year", "/year"
        ]
    ) or bool(re.search(r"\bpa\b", text))

    if "crore" in text:
        multiplier = Decimal("10000000")

    elif any(word in text for word in ["lpa", "lakh", "lakhs", "lac", "lacs"]):
        multiplier = Decimal("100000")

    elif re.search(r"\b(?:k|thousand)\b", text):
        multiplier = Decimal("1000")

    else:
        multiplier = Decimal("1")

    values = [value * multiplier for value in values]

    if is_annual:
        values = [value / Decimal("12") for value in values]

    return min(values), max(values)


# --------------------------------------------------
# JOB LIST
# --------------------------------------------------

def job_list(request):

    jobs = Job.objects.filter(
        is_active=True
    ).select_related("recruiter")

    search = request.GET.get("search", "").strip()
    location = request.GET.get("location", "").strip()
    category = request.GET.get("category", "").strip()
    experience = request.GET.get("experience", "").strip()
    job_type = request.GET.get("job_type", "").strip()

    salary_min = request.GET.get("salary_min", "").strip()
    salary_max = request.GET.get("salary_max", "").strip()

    sort = request.GET.get("sort", "latest").strip()

    if search:
        jobs = jobs.filter(
            Q(title__icontains=search)
            | Q(company_name__icontains=search)
            | Q(skills_required__icontains=search)
            | Q(description__icontains=search)
            | Q(requirements__icontains=search)
        )

    if location:
        jobs = jobs.filter(location__icontains=location)

    if category:
        jobs = jobs.filter(category=category)

    if experience:
        jobs = jobs.filter(experience=experience)

    if job_type:
        jobs = jobs.filter(job_type=job_type)

    minimum_filter = None
    maximum_filter = None

    try:
        if salary_min:
            value = Decimal(salary_min)
            if value.is_finite() and value >= 0:
                minimum_filter = value
    except InvalidOperation:
        minimum_filter = None

    try:
        if salary_max:
            value = Decimal(salary_max)
            if value.is_finite() and value >= 0:
                maximum_filter = value
    except InvalidOperation:
        maximum_filter = None

    if (
        minimum_filter is not None
        and maximum_filter is not None
        and minimum_filter > maximum_filter
    ):
        minimum_filter, maximum_filter = maximum_filter, minimum_filter

    if minimum_filter is not None or maximum_filter is not None:

        filtered_jobs = []

        for job in jobs:
            salary_range = parse_salary(job.salary)

            if salary_range is None:
                continue

            job_minimum, job_maximum = salary_range

            matches_minimum = (
                minimum_filter is None
                or job_maximum >= minimum_filter
            )

            matches_maximum = (
                maximum_filter is None
                or job_minimum <= maximum_filter
            )

            if matches_minimum and matches_maximum:
                filtered_jobs.append(job)

        jobs = filtered_jobs

    if sort == "oldest":

        if isinstance(jobs, list):
            jobs.sort(key=lambda job: job.created_at)
        else:
            jobs = jobs.order_by("created_at")

    elif sort == "salary_low":

        job_data = list(jobs)

        salary_jobs = [
            job for job in job_data
            if parse_salary(job.salary) is not None
        ]

        salary_jobs.sort(
            key=lambda job: parse_salary(job.salary)[0]
        )

        jobs_without_salary = [
            job for job in job_data
            if parse_salary(job.salary) is None
        ]

        jobs = salary_jobs + jobs_without_salary

    elif sort == "salary_high":

        job_data = list(jobs)

        salary_jobs = [
            job for job in job_data
            if parse_salary(job.salary) is not None
        ]

        salary_jobs.sort(
            key=lambda job: parse_salary(job.salary)[1],
            reverse=True
        )

        jobs_without_salary = [
            job for job in job_data
            if parse_salary(job.salary) is None
        ]

        jobs = salary_jobs + jobs_without_salary

    else:

        sort = "latest"

        if isinstance(jobs, list):
            jobs.sort(
                key=lambda job: job.created_at,
                reverse=True
            )
        else:
            jobs = jobs.order_by("-created_at")

    total_jobs = len(jobs) if isinstance(jobs, list) else jobs.count()

    paginator = Paginator(jobs, 8)
    page_obj = paginator.get_page(request.GET.get("page"))

    saved_job_ids = []

    if request.user.is_authenticated:
        saved_job_ids = list(
            SavedJob.objects.filter(
                candidate=request.user
            ).values_list("job_id", flat=True)
        )

    query_parameters = request.GET.copy()
    query_parameters.pop("page", None)

    return render(
        request,
        "jobs/job_list.html",
        {
            "jobs": page_obj,
            "page_obj": page_obj,
            "total_jobs": total_jobs,
            "saved_job_ids": saved_job_ids,
            "categories": Job.CATEGORY_CHOICES,
            "experiences": Job.EXPERIENCE_CHOICES,
            "job_types": Job.JOB_TYPE_CHOICES,
            "query_string": query_parameters.urlencode(),
            "selected_sort": sort,
        }
    )


# --------------------------------------------------
# JOB DETAIL
# --------------------------------------------------

def job_detail(request, job_id):

    job = get_object_or_404(
        Job,
        id=job_id,
        is_active=True
    )

    is_saved = False
    has_applied = False

    if request.user.is_authenticated:

        is_saved = SavedJob.objects.filter(
            candidate=request.user,
            job=job
        ).exists()

        has_applied = JobApplication.objects.filter(
            candidate=request.user,
            job=job
        ).exists()

    return render(
        request,
        "jobs/job_detail.html",
        {
            "job": job,
            "is_saved": is_saved,
            "has_applied": has_applied,
        }
    )


# --------------------------------------------------
# POST JOB
# --------------------------------------------------

@login_required
def post_job(request):

    if (
        not request.user.groups.filter(name="Recruiter").exists()
        and not request.user.is_staff
    ):
        return HttpResponseForbidden("Only recruiters can post jobs.")

    approval_response = require_company_approval(request)

    if approval_response:
        return approval_response

    if request.method == "POST":

        form = JobForm(request.POST)

        if form.is_valid():

            job = form.save(commit=False)
            job.recruiter = request.user
            job.save()

            if job.is_active:

                candidates = User.objects.filter(
                    is_active=True,
                    is_staff=False
                ).exclude(
                    groups__name="Recruiter"
                ).exclude(
                    id=request.user.id
                ).distinct()

                for candidate in candidates:

                    create_notification(
                        recipient=candidate,
                        title="New Job Opportunity",
                        message=(
                            f"A new job opportunity is available: "
                            f"{job.title} at {job.company_name}."
                        ),
                        notification_type="job",
                        link=f"/jobs/{job.id}/"
                    )

            messages.success(request, "Job posted successfully!")

            return redirect("jobs:recruiter_jobs")

    else:
        form = JobForm()

    return render(
        request,
        "jobs/job_form.html",
        {
            "form": form,
            "page_title": "Post a New Job"
        }
    )


# --------------------------------------------------
# EDIT JOB
# --------------------------------------------------

@login_required
def edit_job(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    if job.recruiter != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You cannot edit this job.")

    if request.method == "POST":

        form = JobForm(request.POST, instance=job)

        if form.is_valid():

            if (
                not job.is_active
                and form.cleaned_data.get("is_active", False)
            ):

                approval_response = require_company_approval(request)

                if approval_response:
                    return approval_response

            form.save()

            messages.success(request, "Job updated successfully!")

            return redirect("jobs:recruiter_jobs")

    else:
        form = JobForm(instance=job)

    return render(
        request,
        "jobs/job_form.html",
        {
            "form": form,
            "page_title": "Edit Job"
        }
    )


# --------------------------------------------------
# DELETE JOB
# --------------------------------------------------

@login_required
def delete_job(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    if job.recruiter != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You cannot delete this job.")

    if request.method == "POST":

        job.delete()

        messages.success(request, "Job deleted successfully!")

        return redirect("jobs:recruiter_jobs")

    return render(
        request,
        "jobs/job_confirm_delete.html",
        {"job": job}
    )


# --------------------------------------------------
# RECRUITER JOBS
# --------------------------------------------------

@login_required
def recruiter_jobs(request):

    if (
        not request.user.groups.filter(name="Recruiter").exists()
        and not request.user.is_staff
    ):
        return HttpResponseForbidden("Only recruiters can view this page.")

    jobs = Job.objects.filter(
        recruiter=request.user
    ).order_by("-created_at")

    return render(
        request,
        "jobs/recruiter_jobs.html",
        {
            "jobs": jobs,
            "active_jobs_count": jobs.filter(is_active=True).count(),
            "inactive_jobs_count": jobs.filter(is_active=False).count(),
            "total_applications": JobApplication.objects.filter(
                job__recruiter=request.user
            ).count(),
        }
    )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE JOB
# --------------------------------------------------

@login_required
@require_POST
def toggle_job_status(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    if job.recruiter != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You cannot change this job status.")

    if not job.is_active:

        approval_response = require_company_approval(request)

        if approval_response:
            return approval_response

    job.is_active = not job.is_active
    job.save(update_fields=["is_active"])

    if job.is_active:

        messages.success(
            request,
            f'"{job.title}" is now active and visible to candidates.'
        )

    else:

        messages.warning(
            request,
            f'"{job.title}" is now inactive and hidden from candidates.'
        )

    return redirect("jobs:recruiter_jobs")


# --------------------------------------------------
# SAVE JOB
# --------------------------------------------------

@login_required
@require_POST
def save_job(request, job_id):

    job = get_object_or_404(
        Job,
        id=job_id,
        is_active=True
    )

    if (
        request.user.groups.filter(name="Recruiter").exists()
        and not request.user.is_staff
    ):
        return HttpResponseForbidden("Recruiters cannot save jobs.")

    try:

        saved, created = SavedJob.objects.get_or_create(
            candidate=request.user,
            job=job
        )

        if created:
            messages.success(request, "Job saved successfully!")
        else:
            messages.info(request, "This job is already saved.")

    except IntegrityError:

        messages.info(request, "This job is already saved.")

    return redirect(
        request.META.get("HTTP_REFERER", "jobs:job_list")
    )


# --------------------------------------------------
# UNSAVE JOB
# --------------------------------------------------

@login_required
@require_POST
def unsave_job(request, job_id):

    saved_job = SavedJob.objects.filter(
        candidate=request.user,
        job_id=job_id
    )

    deleted_count, _ = saved_job.delete()

    if deleted_count > 0:
        messages.success(request, "Saved job removed successfully!")
    else:
        messages.warning(request, "This job is not in your saved list.")

    return redirect("jobs:saved_jobs")


# --------------------------------------------------
# SAVED JOBS
# --------------------------------------------------

@login_required
def saved_jobs(request):

    saved = SavedJob.objects.filter(
        candidate=request.user
    ).select_related(
        "job"
    ).order_by("-saved_at")

    return render(
        request,
        "jobs/saved_jobs.html",
        {"saved_jobs": saved}
    )


# --------------------------------------------------
# APPLY FOR JOB
# --------------------------------------------------

@login_required
def apply_job(request, job_id):

    job = get_object_or_404(
        Job,
        id=job_id,
        is_active=True
    )

    if (
        request.user.groups.filter(name="Recruiter").exists()
        and not request.user.is_staff
    ):
        return HttpResponseForbidden("Recruiters cannot apply for jobs.")

    if JobApplication.objects.filter(
        candidate=request.user,
        job=job
    ).exists():

        messages.warning(
            request,
            "You have already applied for this job."
        )

        return redirect("jobs:my_applications")

    resume = Resume.objects.filter(
        user=request.user
    ).first()

    if not resume or not resume.resume_file:

        messages.warning(
            request,
            "Please upload your resume before applying for a job."
        )

        return redirect("resumes:upload")

    if request.method == "POST":

        form = JobApplicationForm(request.POST)

        if form.is_valid():

            try:

                application = form.save(commit=False)
                application.candidate = request.user
                application.job = job
                application.save()

            except IntegrityError:

                messages.warning(
                    request,
                    "You have already applied for this job."
                )

                return redirect("jobs:my_applications")

            candidate_name = (
                request.user.get_full_name()
                or request.user.username
            )

            create_notification(
                recipient=job.recruiter,
                title="New Job Application",
                message=(
                    f"{candidate_name} has applied for "
                    f"the job: {job.title}."
                ),
                notification_type="application",
                link=f"/jobs/{job.id}/applicants/"
            )

            messages.success(
                request,
                "Application submitted successfully! "
                "Your uploaded resume has been linked to your application."
            )

            return redirect("jobs:my_applications")

    else:
        form = JobApplicationForm()

    return render(
        request,
        "jobs/apply_job.html",
        {
            "job": job,
            "form": form,
            "resume": resume,
        }
    )


# --------------------------------------------------
# MY APPLICATIONS
# --------------------------------------------------

@login_required
def my_applications(request):

    applications = JobApplication.objects.filter(
        candidate=request.user
    ).select_related("job")

    return render(
        request,
        "jobs/my_applications.html",
        {"applications": applications}
    )


# --------------------------------------------------
# RECRUITER APPLICANTS
# --------------------------------------------------

@login_required
def recruiter_applicants(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    if job.recruiter != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You cannot view these applicants.")

    applications = JobApplication.objects.filter(
        job=job
    ).select_related(
        "candidate",
        "job",
        "candidate__resume"
    )

    return render(
        request,
        "jobs/recruiter_applicants.html",
        {
            "job": job,
            "applications": applications,
            "statuses": JobApplication.STATUS_CHOICES,
        }
    )


# --------------------------------------------------
# APPLICATION RESUME
# --------------------------------------------------

@login_required
def application_resume(request, application_id):

    application = get_object_or_404(
        JobApplication.objects.select_related(
            "job",
            "candidate",
            "job__recruiter"
        ),
        id=application_id
    )

    if (
        application.job.recruiter != request.user
        and not request.user.is_staff
    ):

        return HttpResponseForbidden(
            "You are not allowed to access this resume."
        )

    resume = Resume.objects.filter(
        user=application.candidate
    ).first()

    if not resume or not resume.resume_file:

        messages.error(
            request,
            "Resume is not available for this candidate."
        )

        return redirect(
            "jobs:recruiter_applicants",
            job_id=application.job.id
        )

    try:

        resume_file = resume.resume_file.open("rb")
        filename = os.path.basename(resume.resume_file.name)

        return FileResponse(
            resume_file,
            as_attachment=False,
            filename=filename,
            content_type="application/pdf"
        )

    except (OSError, ValueError):

        messages.error(
            request,
            "Unable to open this candidate's resume."
        )

        return redirect(
            "jobs:recruiter_applicants",
            job_id=application.job.id
        )


# --------------------------------------------------
# UPDATE APPLICATION STATUS
# --------------------------------------------------

@login_required
def update_application_status(request, application_id):

    application = get_object_or_404(
        JobApplication.objects.select_related(
            "job",
            "candidate"
        ),
        id=application_id
    )

    if (
        application.job.recruiter != request.user
        and not request.user.is_staff
    ):

        return HttpResponseForbidden(
            "You cannot update this application."
        )

    if request.method == "POST":

        new_status = request.POST.get("status")
        valid_statuses = dict(JobApplication.STATUS_CHOICES)

        if new_status in valid_statuses:

            old_status = application.status

            if old_status != new_status:

                application.status = new_status

                application.save(
                    update_fields=["status", "updated_at"]
                )

                create_notification(
                    recipient=application.candidate,
                    title="Application Status Updated",
                    message=(
                        f"Your application for "
                        f"{application.job.title} at "
                        f"{application.job.company_name} "
                        f"has been updated to {new_status}."
                    ),
                    notification_type="application",
                    link="/jobs/applications/"
                )

                messages.success(
                    request,
                    "Application status updated."
                )

            else:

                messages.info(
                    request,
                    "Application already has this status."
                )

        else:

            messages.error(
                request,
                "Invalid application status."
            )

    return redirect(
        "jobs:recruiter_applicants",
        job_id=application.job.id
    )