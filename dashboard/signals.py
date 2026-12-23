from django.db.models.signals import pre_save, post_save
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver
from django.contrib.auth.models import User

from dashboard.models import ActivityLog
from jobs.models import Job, JobApplication
from interviews.models import Interview


def get_ip_address(request):

    if not request:
        return None

    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    return request.META.get("REMOTE_ADDR")


def create_activity(
    actor,
    action,
    description,
    target_type="",
    target_id=None,
    request=None
):

    ActivityLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        description=description,
        target_type=target_type,
        target_id=target_id,
        ip_address=get_ip_address(request)
    )


# ==========================================
# USER REGISTRATION
# ==========================================

@receiver(post_save, sender=User)
def track_user_registration(sender, instance, created, **kwargs):

    if created and not kwargs.get("raw", False):

        create_activity(
            actor=instance,
            action="USER_REGISTERED",
            description=f"New user account '{instance.username}' was created.",
            target_type="User",
            target_id=instance.id
        )


# ==========================================
# USER LOGIN
# ==========================================

@receiver(user_logged_in)
def track_user_login(sender, request, user, **kwargs):

    create_activity(
        actor=user,
        action="LOGIN",
        description=f"{user.username} logged into JobConnect.",
        target_type="User",
        target_id=user.id,
        request=request
    )


# ==========================================
# USER LOGOUT
# ==========================================

@receiver(user_logged_out)
def track_user_logout(sender, request, user, **kwargs):

    if user:

        create_activity(
            actor=user,
            action="LOGOUT",
            description=f"{user.username} logged out of JobConnect.",
            target_type="User",
            target_id=user.id,
            request=request
        )


# ==========================================
# JOB STATUS TRACKING
# ==========================================

@receiver(pre_save, sender=Job)
def remember_job_status(sender, instance, **kwargs):

    if instance.pk:

        previous = Job.objects.filter(
            pk=instance.pk
        ).values("is_active").first()

        instance._previous_is_active = (
            previous["is_active"] if previous else None
        )

    else:
        instance._previous_is_active = None


@receiver(post_save, sender=Job)
def track_job_activity(sender, instance, created, **kwargs):

    if created:

        create_activity(
            actor=instance.recruiter,
            action="JOB_CREATED",
            description=f"New job '{instance.title}' was posted by {instance.company_name}.",
            target_type="Job",
            target_id=instance.id
        )

    elif instance._previous_is_active is not None:

        if instance._previous_is_active != instance.is_active:

            status = "activated" if instance.is_active else "deactivated"

            create_activity(
                actor=instance.recruiter,
                action="JOB_STATUS_CHANGED",
                description=f"Job '{instance.title}' was {status}.",
                target_type="Job",
                target_id=instance.id
            )


# ==========================================
# APPLICATION STATUS TRACKING
# ==========================================

@receiver(pre_save, sender=JobApplication)
def remember_application_status(sender, instance, **kwargs):

    if instance.pk:

        previous = JobApplication.objects.filter(
            pk=instance.pk
        ).values("status").first()

        instance._previous_status = (
            previous["status"] if previous else None
        )

    else:
        instance._previous_status = None


@receiver(post_save, sender=JobApplication)
def track_application_activity(sender, instance, created, **kwargs):

    candidate = instance.candidate
    job = instance.job

    if created:

        create_activity(
            actor=candidate,
            action="APPLICATION_CREATED",
            description=(
                f"{candidate.username} applied for "
                f"'{job.title}' at {job.company_name}."
            ),
            target_type="JobApplication",
            target_id=instance.id
        )

    elif instance._previous_status is not None:

        if instance._previous_status != instance.status:

            create_activity(
                actor=candidate,
                action="APPLICATION_STATUS_CHANGED",
                description=(
                    f"Application status for '{job.title}' "
                    f"changed from '{instance._previous_status}' "
                    f"to '{instance.status}'."
                ),
                target_type="JobApplication",
                target_id=instance.id
            )


# ==========================================
# INTERVIEW ACTIVITY TRACKING
# ==========================================

@receiver(pre_save, sender=Interview)
def remember_interview_details(sender, instance, **kwargs):

    if instance.pk:

        previous = Interview.objects.filter(
            pk=instance.pk
        ).values(
            "status",
            "scheduled_at",
            "result"
        ).first()

        instance._previous_interview_details = previous

    else:
        instance._previous_interview_details = None


@receiver(post_save, sender=Interview)
def track_interview_activity(sender, instance, created, **kwargs):

    job_title = instance.application.job.title

    if created:

        create_activity(
            actor=instance.recruiter,
            action="INTERVIEW_CREATED",
            description=(
                f"An interview was scheduled for '{job_title}'."
            ),
            target_type="Interview",
            target_id=instance.id
        )

    else:

        previous = instance._previous_interview_details

        if previous:

            current = {
                "status": instance.status,
                "scheduled_at": instance.scheduled_at,
                "result": instance.result
            }

            if (
                previous["status"] != current["status"]
                or previous["scheduled_at"] != current["scheduled_at"]
                or previous["result"] != current["result"]
            ):

                create_activity(
                    actor=instance.recruiter,
                    action="INTERVIEW_UPDATED",
                    description=(
                        f"Interview for '{job_title}' was updated. "
                        f"Current status: {instance.status}; "
                        f"result: {instance.result}."
                    ),
                    target_type="Interview",
                    target_id=instance.id
                )