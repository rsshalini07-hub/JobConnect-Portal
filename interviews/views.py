from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import UserProfile
from jobs.models import JobApplication
from notifications.services import create_notification

from .models import Interview, InterviewRescheduleRequest
from .forms import (
    InterviewForm,
    RescheduleRequestForm,
    InterviewFeedbackForm,
)


# --------------------------------------------------
# COMMON NOTIFICATION FUNCTION
# --------------------------------------------------

def send_interview_notification(recipient, title, message, link):
    create_notification(
        recipient=recipient,
        title=title,
        message=message,
        notification_type="interview",
        link=link,
    )


# --------------------------------------------------
# ROLE ACCESS FUNCTION
# --------------------------------------------------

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


# --------------------------------------------------
# COMMON OWNERSHIP FUNCTIONS
# --------------------------------------------------

def get_recruiter_interview(request, interview_id):
    return get_object_or_404(
        Interview,
        id=interview_id,
        recruiter=request.user
    )


def get_candidate_interview(request, interview_id):
    return get_object_or_404(
        Interview,
        id=interview_id,
        application__candidate=request.user
    )


# --------------------------------------------------
# SCHEDULE INTERVIEW
# --------------------------------------------------

@login_required
def schedule_interview(request, application_id):

    application = get_object_or_404(
        JobApplication,
        id=application_id,
        job__recruiter=request.user
    )

    if application.status not in ["Shortlisted", "Under Review"]:
        messages.error(
            request,
            "Only shortlisted or under-review applicants can be scheduled."
        )
        return redirect(
            "jobs:recruiter_applicants",
            job_id=application.job.id
        )

    if request.method == "POST":

        form = InterviewForm(request.POST)

        if form.is_valid():

            interview = form.save(commit=False)
            interview.application = application
            interview.recruiter = request.user
            interview.save()

            send_interview_notification(
                application.candidate,
                "Interview Scheduled",
                (
                    f"Your {interview.interview_round} interview for "
                    f"{application.job.title} at "
                    f"{application.job.company_name} has been scheduled."
                ),
                f"/interviews/my-interviews/{interview.id}/"
            )

            messages.success(
                request,
                "Interview scheduled successfully."
            )

            return redirect("interviews:recruiter_interviews")

    else:
        form = InterviewForm()

    return render(
        request,
        "interviews/schedule_interview.html",
        {
            "form": form,
            "application": application,
        }
    )


# --------------------------------------------------
# RECRUITER INTERVIEW LIST
# --------------------------------------------------

@login_required
def recruiter_interviews(request):

    access_response = recruiter_role_required(request)

    if access_response:
        return access_response

    interviews = Interview.objects.filter(
        recruiter=request.user
    ).select_related(
        "application__candidate",
        "application__job"
    )

    total_interviews = interviews.count()

    upcoming_interviews = interviews.filter(
        scheduled_at__gte=timezone.now(),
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

    context = {
        "interviews": interviews,
        "total_interviews": total_interviews,
        "upcoming_interviews": upcoming_interviews,
        "completed_interviews": completed_interviews,
        "cancelled_interviews": cancelled_interviews,
        "selected_candidates": selected_candidates,
        "rejected_candidates": rejected_candidates,
    }

    return render(
        request,
        "interviews/recruiter_interviews.html",
        context
    )


# --------------------------------------------------
# CANDIDATE INTERVIEW LIST
# --------------------------------------------------

@login_required
def candidate_interviews(request):

    interviews = Interview.objects.filter(
        application__candidate=request.user
    ).select_related(
        "application__job",
        "recruiter"
    )

    upcoming = interviews.filter(
        scheduled_at__gt=timezone.now(),
        status__in=["Scheduled", "Rescheduled"]
    )

    completed = interviews.filter(
        status="Completed"
    )

    other_interviews = interviews.exclude(
        status__in=["Scheduled", "Rescheduled", "Completed"]
    )

    return render(
        request,
        "interviews/candidate_interviews.html",
        {
            "upcoming": upcoming,
            "completed": completed,
            "other_interviews": other_interviews,
        }
    )


# --------------------------------------------------
# INTERVIEW DETAILS
# --------------------------------------------------

@login_required
def interview_detail(request, interview_id):

    interview = get_object_or_404(
        Interview.objects.select_related(
            "application__candidate",
            "application__job",
            "recruiter"
        ),
        id=interview_id
    )

    is_recruiter = interview.recruiter_id == request.user.id
    is_candidate = interview.application.candidate_id == request.user.id

    if not (
        is_recruiter
        or is_candidate
        or request.user.is_staff
    ):
        messages.error(
            request,
            "You are not allowed to view this interview."
        )
        return redirect("home")

    return render(
        request,
        "interviews/interview_detail.html",
        {
            "interview": interview,
            "is_recruiter": is_recruiter or request.user.is_staff,
            "is_candidate": is_candidate,
        }
    )


# --------------------------------------------------
# EDIT INTERVIEW
# --------------------------------------------------

@login_required
def edit_interview(request, interview_id):

    interview = get_recruiter_interview(request, interview_id)

    if interview.status in ["Completed", "Cancelled", "No Show"]:
        messages.error(
            request,
            "This interview can no longer be edited."
        )
        return redirect("interviews:recruiter_interviews")

    if request.method == "POST":

        form = InterviewForm(
            request.POST,
            instance=interview
        )

        if form.is_valid():

            updated = form.save()
            updated.status = "Rescheduled"
            updated.save()

            local_scheduled_at = timezone.localtime(
                updated.scheduled_at
            )

            send_interview_notification(
                updated.application.candidate,
                "Interview Updated",
                (
                    f"Your interview for {updated.application.job.title} "
                    f"has been updated. New date: "
                    f"{local_scheduled_at:%d %b %Y, %I:%M %p}."
                ),
                f"/interviews/my-interviews/{updated.id}/"
            )

            messages.success(
                request,
                "Interview updated successfully."
            )

            return redirect("interviews:recruiter_interviews")

    else:
        form = InterviewForm(instance=interview)

    return render(
        request,
        "interviews/schedule_interview.html",
        {
            "form": form,
            "application": interview.application,
            "edit_mode": True,
        }
    )


# --------------------------------------------------
# CANCEL INTERVIEW
# --------------------------------------------------

@require_POST
@login_required
def cancel_interview(request, interview_id):

    interview = get_recruiter_interview(request, interview_id)

    if interview.status in ["Completed", "Cancelled"]:
        messages.error(
            request,
            "This interview cannot be cancelled."
        )
        return redirect("interviews:recruiter_interviews")

    interview.status = "Cancelled"
    interview.save()

    send_interview_notification(
        interview.application.candidate,
        "Interview Cancelled",
        (
            f"Your interview for {interview.application.job.title} "
            f"has been cancelled."
        ),
        f"/interviews/my-interviews/{interview.id}/"
    )

    messages.success(
        request,
        "Interview cancelled successfully."
    )

    return redirect("interviews:recruiter_interviews")


# --------------------------------------------------
# CANDIDATE REQUEST RESCHEDULE
# --------------------------------------------------

@login_required
def request_reschedule(request, interview_id):

    interview = get_candidate_interview(request, interview_id)

    if interview.status not in ["Scheduled", "Rescheduled"]:
        messages.error(
            request,
            "Reschedule requests are not available for this interview."
        )
        return redirect("interviews:candidate_interviews")

    pending = interview.reschedule_requests.filter(
        status="Pending"
    ).exists()

    if pending:
        messages.error(
            request,
            "You already have a pending reschedule request."
        )
        return redirect("interviews:candidate_interviews")

    if request.method == "POST":

        form = RescheduleRequestForm(request.POST)

        if form.is_valid():

            reschedule = form.save(commit=False)
            reschedule.interview = interview
            reschedule.candidate = request.user
            reschedule.save()

            send_interview_notification(
                interview.recruiter,
                "Interview Reschedule Request",
                (
                    f"{request.user.username} requested a new date "
                    f"for the {interview.interview_round} interview."
                ),
                f"/interviews/reschedule-requests/{reschedule.id}/"
            )

            messages.success(
                request,
                "Reschedule request submitted successfully."
            )

            return redirect("interviews:candidate_interviews")

    else:
        form = RescheduleRequestForm()

    return render(
        request,
        "interviews/reschedule_request.html",
        {
            "form": form,
            "interview": interview,
        }
    )


# --------------------------------------------------
# RECRUITER APPROVE / REJECT RESCHEDULE REQUEST
# --------------------------------------------------

@login_required
def manage_reschedule(request, request_id):

    if request.method == "POST":

        with transaction.atomic():

            try:
                reschedule = (
                    InterviewRescheduleRequest.objects
                    .select_for_update()
                    .get(
                        id=request_id,
                        interview__recruiter=request.user
                    )
                )

            except InterviewRescheduleRequest.DoesNotExist:
                messages.error(
                    request,
                    "Reschedule request not found."
                )
                return redirect("interviews:recruiter_interviews")

            if reschedule.status != "Pending":
                messages.error(
                    request,
                    "This request has already been processed."
                )
                return redirect("interviews:recruiter_interviews")

            action = request.POST.get("action")

            response = request.POST.get(
                "recruiter_response", ""
            ).strip()

            if action not in ["approve", "reject"]:
                messages.error(
                    request,
                    "Invalid request."
                )
                return redirect(
                    "interviews:manage_reschedule",
                    request_id=request_id
                )

            interview = reschedule.interview

            if action == "approve":

                if interview.status not in ["Scheduled", "Rescheduled"]:
                    messages.error(
                        request,
                        "This interview can no longer be rescheduled."
                    )
                    return redirect("interviews:recruiter_interviews")

                interview.scheduled_at = reschedule.requested_at
                interview.status = "Rescheduled"

                interview.save(
                    update_fields=["scheduled_at", "status"]
                )

                reschedule.status = "Approved"

                notification_title = "Reschedule Approved"

                local_scheduled_at = timezone.localtime(
                    interview.scheduled_at
                )

                notification_message = (
                    f"Your interview has been rescheduled to "
                    f"{local_scheduled_at:%d %b %Y, %I:%M %p}."
                )

            else:

                reschedule.status = "Rejected"

                notification_title = "Reschedule Request Rejected"

                notification_message = (
                    "Your interview reschedule request was rejected."
                )

            reschedule.recruiter_response = response

            reschedule.save(
                update_fields=["status", "recruiter_response"]
            )

            candidate = reschedule.candidate
            interview_link = (
                f"/interviews/my-interviews/{interview.id}/"
            )

            transaction.on_commit(
                lambda: send_interview_notification(
                    candidate,
                    notification_title,
                    notification_message,
                    interview_link
                )
            )

        messages.success(
            request,
            "Reschedule request processed."
        )

        return redirect("interviews:recruiter_interviews")

    reschedule = get_object_or_404(
        InterviewRescheduleRequest.objects.select_related(
            "interview",
            "candidate",
            "interview__application__job"
        ),
        id=request_id,
        interview__recruiter=request.user
    )

    return render(
        request,
        "interviews/manage_reschedule.html",
        {
            "reschedule": reschedule,
        }
    )


# --------------------------------------------------
# INTERVIEW FEEDBACK
# --------------------------------------------------

@login_required
def interview_feedback(request, interview_id):

    interview = get_recruiter_interview(request, interview_id)

    if interview.status == "Cancelled":
        messages.error(
            request,
            "Cancelled interviews cannot receive feedback."
        )
        return redirect(
            "interviews:interview_detail",
            interview_id=interview.id
        )

    if request.method == "POST":

        old_status = interview.status
        old_result = interview.result

        form = InterviewFeedbackForm(
            request.POST,
            instance=interview
        )

        if form.is_valid():

            updated_interview = form.save()

            result_changed = (
                old_status != updated_interview.status
                or old_result != updated_interview.result
            )

            if (
                updated_interview.status == "Completed"
                and result_changed
            ):

                send_interview_notification(
                    updated_interview.application.candidate,
                    "Interview Result Updated",
                    (
                        f"Your interview result for "
                        f"{updated_interview.application.job.title} "
                        f"is {updated_interview.result}."
                    ),
                    f"/interviews/my-interviews/{updated_interview.id}/"
                )

            messages.success(
                request,
                "Interview feedback saved successfully."
            )

            return redirect(
                "interviews:interview_detail",
                interview_id=interview.id
            )

    else:
        form = InterviewFeedbackForm(instance=interview)

    return render(
        request,
        "interviews/interview_feedback.html",
        {
            "interview": interview,
            "form": form,
        }
    )