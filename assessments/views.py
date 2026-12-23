from datetime import timedelta

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.views.decorators.http import require_POST

from jobs.models import JobApplication
from notifications.services import create_notification

from .models import (
    Assessment,
    AssessmentQuestion,
    AssessmentOption,
    AssessmentAttempt,
    AssessmentAnswer,
)

from .forms import AssessmentForm, AssessmentQuestionForm


def is_recruiter(user):
    return (
        user.is_authenticated
        and (
            user.is_staff
            or user.groups.filter(name="Recruiter").exists()
        )
    )


def get_recruiter_assessment(request, assessment_id):
    assessment = get_object_or_404(
        Assessment.objects.select_related("job", "recruiter"),
        id=assessment_id
    )

    if assessment.recruiter != request.user and not request.user.is_staff:
        raise PermissionDenied

    return assessment


def get_candidate_application(request, assessment):
    return get_object_or_404(
        JobApplication.objects.select_related(
            "candidate",
            "job"
        ),
        candidate=request.user,
        job=assessment.job
    )


def record_attempt_answers(attempt, questions, submitted_data=None):
    """
    Save submitted answers and calculate the score.
    Unanswered questions are also recorded with zero marks.
    """

    score = 0

    for question in questions:

        option_id = None

        if submitted_data is not None:
            option_id = submitted_data.get(
                f"question_{question.id}"
            )

        selected_option = None

        if option_id:
            selected_option = AssessmentOption.objects.filter(
                id=option_id,
                question=question
            ).first()

        is_correct = bool(
            selected_option and selected_option.is_correct
        )

        marks_awarded = question.marks if is_correct else 0

        score += marks_awarded

        AssessmentAnswer.objects.update_or_create(
            attempt=attempt,
            question=question,
            defaults={
                "selected_option": selected_option,
                "is_correct": is_correct,
                "marks_awarded": marks_awarded,
            }
        )

    return score


def send_assessment_notification(assessment, candidate, expired=False):
    if expired:
        title = "Assessment Time Expired"
        message = (
            f"{candidate.username}'s time expired for "
            f"the assessment: {assessment.title}."
        )
    else:
        title = "Assessment Submitted"
        message = (
            f"{candidate.username} submitted "
            f"the assessment: {assessment.title}."
        )

    create_notification(
        recipient=assessment.recruiter,
        title=title,
        message=message,
        notification_type="assessment",
        link=f"/assessments/recruiter/{assessment.id}/results/"
    )


@login_required
def recruiter_assessments(request):

    if not is_recruiter(request.user):
        raise PermissionDenied

    assessments = Assessment.objects.filter(
        recruiter=request.user
    ).select_related("job")

    active_assessments_count = assessments.filter(
        is_active=True
    ).count()

    inactive_assessments_count = assessments.filter(
        is_active=False
    ).count()

    context = {
        "assessments": assessments,
        "active_assessments_count": active_assessments_count,
        "inactive_assessments_count": inactive_assessments_count,
    }

    return render(
        request,
        "assessments/recruiter_list.html",
        context
    )


@login_required
def create_assessment(request):

    if not is_recruiter(request.user):
        raise PermissionDenied

    if request.method == "POST":

        form = AssessmentForm(
            request.POST,
            recruiter=request.user
        )

        if form.is_valid():

            assessment = form.save(commit=False)
            assessment.recruiter = request.user
            assessment.save()

            messages.success(
                request,
                "Assessment created successfully. Add questions now."
            )

            return redirect(
                "assessments:add_question",
                assessment_id=assessment.id
            )

    else:
        form = AssessmentForm(recruiter=request.user)

    return render(
        request,
        "assessments/create_assessment.html",
        {"form": form}
    )


@login_required
def add_question(request, assessment_id):

    if not is_recruiter(request.user):
        raise PermissionDenied

    assessment = get_recruiter_assessment(
        request,
        assessment_id
    )

    if request.method == "POST":

        form = AssessmentQuestionForm(request.POST)

        if form.is_valid():

            if assessment.attempts.exists():
                messages.error(
                    request,
                    "Questions cannot be changed after candidates start this assessment."
                )
                return redirect(
                    "assessments:add_question",
                    assessment_id=assessment.id
                )

            with transaction.atomic():

                question = form.save(commit=False)
                question.assessment = assessment
                question.save()

                correct_option = form.cleaned_data["correct_option"]

                for letter in ["A", "B", "C", "D"]:

                    AssessmentOption.objects.create(
                        question=question,
                        option_text=form.cleaned_data[
                            f"option_{letter.lower()}"
                        ],
                        is_correct=(letter == correct_option)
                    )

                assessment.total_marks = (
                    assessment.questions.aggregate(
                        total=Sum("marks")
                    )["total"] or 0
                )

                assessment.save(update_fields=["total_marks"])

            messages.success(
                request,
                "Question added successfully."
            )

            return redirect(
                "assessments:add_question",
                assessment_id=assessment.id
            )

    else:
        form = AssessmentQuestionForm()

    return render(
        request,
        "assessments/add_question.html",
        {
            "assessment": assessment,
            "form": form,
            "questions": assessment.questions.all(),
        }
    )


@login_required
def candidate_assessments(request):

    applications = JobApplication.objects.filter(
        candidate=request.user
    ).select_related("job")

    job_ids = applications.values_list("job_id", flat=True)

    assessments = Assessment.objects.filter(
        job_id__in=job_ids,
        is_active=True
    ).select_related("job", "recruiter")

    available_assessments = []

    for assessment in assessments:

        attempt = AssessmentAttempt.objects.filter(
            assessment=assessment,
            application__candidate=request.user
        ).first()

        if attempt:
            continue

        if assessment.is_available and assessment.questions.exists():
            available_assessments.append(assessment)

    return render(
        request,
        "assessments/candidate_list.html",
        {"assessments": available_assessments}
    )


@login_required
def assessment_detail(request, assessment_id):

    assessment = get_object_or_404(
        Assessment.objects.select_related("job"),
        id=assessment_id
    )

    application = get_candidate_application(
        request,
        assessment
    )

    attempt = AssessmentAttempt.objects.filter(
        assessment=assessment,
        application=application
    ).first()

    if attempt:

        if attempt.status in ["Submitted", "Expired"]:
            return redirect(
                "assessments:result",
                attempt_id=attempt.id
            )

        messages.info(
            request,
            "You have already started this assessment."
        )

        return redirect(
            "assessments:take_assessment",
            assessment_id=assessment.id
        )

    if not assessment.is_available:
        messages.error(
            request,
            "This assessment is currently unavailable."
        )
        return redirect("assessments:candidate_list")

    if not assessment.questions.exists():
        messages.error(
            request,
            "This assessment has no questions yet."
        )
        return redirect("assessments:candidate_list")

    return render(
        request,
        "assessments/assessment_detail.html",
        {"assessment": assessment}
    )


@login_required
@require_POST
def start_assessment(request, assessment_id):

    assessment = get_object_or_404(
        Assessment,
        id=assessment_id
    )

    application = get_candidate_application(
        request,
        assessment
    )

    if not assessment.is_available:
        messages.error(
            request,
            "This assessment is currently unavailable."
        )
        return redirect("assessments:candidate_list")

    if not assessment.questions.exists():
        messages.error(
            request,
            "No questions are available."
        )
        return redirect("assessments:candidate_list")

    attempt, created = AssessmentAttempt.objects.get_or_create(
        assessment=assessment,
        application=application,
        defaults={
            "total_marks": assessment.total_marks
        }
    )

    if attempt.status in ["Submitted", "Expired"]:
        return redirect(
            "assessments:result",
            attempt_id=attempt.id
        )

    if created:
        attempt.total_marks = (
            assessment.questions.aggregate(
                total=Sum("marks")
            )["total"] or 0
        )

        attempt.save(update_fields=["total_marks"])

    return redirect(
        "assessments:take_assessment",
        assessment_id=assessment.id
    )


@login_required
def take_assessment(request, assessment_id):

    assessment = get_object_or_404(
        Assessment.objects.prefetch_related(
            "questions__options"
        ),
        id=assessment_id
    )

    application = get_candidate_application(
        request,
        assessment
    )

    attempt = get_object_or_404(
        AssessmentAttempt,
        assessment=assessment,
        application=application
    )

    if attempt.status in ["Submitted", "Expired"]:
        return redirect(
            "assessments:result",
            attempt_id=attempt.id
        )

    deadline = attempt.started_at + timedelta(
        minutes=assessment.duration_minutes
    )

    questions = assessment.questions.all()

    # Check expiry when the candidate opens or refreshes the page.
    if timezone.now() >= deadline:

        with transaction.atomic():

            locked_attempt = AssessmentAttempt.objects.select_for_update().get(
                id=attempt.id
            )

            if locked_attempt.status == "In Progress":

                record_attempt_answers(
                    locked_attempt,
                    questions
                )

                locked_attempt.status = "Expired"
                locked_attempt.submitted_at = timezone.now()

                locked_attempt.save(
                    update_fields=["status", "submitted_at"]
                )

                send_assessment_notification(
                    assessment,
                    request.user,
                    expired=True
                )

        messages.warning(
            request,
            "Assessment time has expired."
        )

        return redirect(
            "assessments:result",
            attempt_id=attempt.id
        )

    if request.method == "POST":

        with transaction.atomic():

            locked_attempt = AssessmentAttempt.objects.select_for_update().get(
                id=attempt.id
            )

            if locked_attempt.status != "In Progress":
                return redirect(
                    "assessments:result",
                    attempt_id=locked_attempt.id
                )

            current_time = timezone.now()

            # The browser sends this marker when its countdown reaches zero.
            # The server deadline is also checked independently.
            timeout_submission = (
                request.POST.get("submission_type") == "timeout"
            )

            timed_out = (
                timeout_submission
                or current_time >= deadline
            )

            # Save answers even when time expires.
            # Unanswered questions receive zero marks.
            score = record_attempt_answers(
                locked_attempt,
                questions,
                request.POST
            )

            locked_attempt.score = score
            locked_attempt.status = (
                "Expired" if timed_out else "Submitted"
            )
            locked_attempt.submitted_at = current_time

            locked_attempt.save(
                update_fields=[
                    "score",
                    "status",
                    "submitted_at"
                ]
            )

            send_assessment_notification(
                assessment,
                request.user,
                expired=timed_out
            )

        if timed_out:
            messages.warning(
                request,
                "Time is over. Your assessment was automatically submitted as expired."
            )
        else:
            messages.success(
                request,
                "Assessment submitted successfully."
            )

        return redirect(
            "assessments:result",
            attempt_id=attempt.id
        )

    remaining_seconds = max(
        0,
        int((deadline - timezone.now()).total_seconds())
    )

    return render(
        request,
        "assessments/take_assessment.html",
        {
            "assessment": assessment,
            "questions": questions,
            "remaining_seconds": remaining_seconds,
        }
    )


@login_required
def assessment_result(request, attempt_id):

    attempt = get_object_or_404(
        AssessmentAttempt.objects.select_related(
            "assessment",
            "application__candidate",
            "application__job"
        ),
        id=attempt_id
    )

    if attempt.application.candidate != request.user:

        if (
            attempt.assessment.recruiter != request.user
            and not request.user.is_staff
        ):
            raise PermissionDenied

    if attempt.status == "In Progress":
        return redirect(
            "assessments:take_assessment",
            assessment_id=attempt.assessment.id
        )

    percentage = 0

    if attempt.total_marks:
        percentage = round(
            (attempt.score / attempt.total_marks) * 100,
            2
        )

    answers = attempt.answers.select_related(
        "question",
        "selected_option"
    )

    return render(
        request,
        "assessments/result.html",
        {
            "attempt": attempt,
            "answers": answers,
            "percentage": percentage,
        }
    )


@login_required
def recruiter_results(request, assessment_id):

    if not is_recruiter(request.user):
        raise PermissionDenied

    assessment = get_recruiter_assessment(
        request,
        assessment_id
    )

    attempts = AssessmentAttempt.objects.filter(
        assessment=assessment
    ).select_related(
        "application__candidate",
        "application__job"
    )

    return render(
        request,
        "assessments/recruiter_results.html",
        {
            "assessment": assessment,
            "attempts": attempts,
        }
    )