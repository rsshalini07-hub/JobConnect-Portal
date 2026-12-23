from django.utils import timezone

from notifications.models import Notification
from notifications.email_service import send_notification_email


RESUME_NOTIFICATION_TITLE = "Your Resume Improvement Suggestions"


def send_resume_improvement_email(user, resume, analysis):
    """
    Send resume improvement suggestions once per uploaded resume version.
    Also create an in-app notification.
    """

    # Avoid duplicate notifications for the same uploaded resume.
    already_sent = Notification.objects.filter(
        recipient=user,
        title=RESUME_NOTIFICATION_TITLE,
        created_at__gte=resume.updated_at,
    ).exists()

    if already_sent:
        return False

    score = analysis.get("score", 0)
    skills = analysis.get("skills", [])
    missing_skills = analysis.get("missing_skills", [])
    suggestions = analysis.get("suggestions", [])

    job_match = analysis.get("job_match") or {}

    message_parts = [
        "Your AI Resume Analysis is ready!",
        "",
        f"Resume Score: {score}%",
    ]

    if skills:
        message_parts.extend([
            "",
            "Detected Skills:",
            ", ".join(map(str, skills)),
        ])

    if missing_skills:
        message_parts.extend([
            "",
            "Skills to Improve:",
            ", ".join(map(str, missing_skills)),
        ])

    if job_match:
        message_parts.extend([
            "",
            f"Selected Job Role: {job_match.get('job_role', '')}",
            f"Job Match: {job_match.get('match_percentage', 0)}%",
        ])

        learning = job_match.get("learning_recommendations", [])

        if learning:
            message_parts.extend(["", "Learning Recommendations:"])

            for item in learning[:5]:
                skill = item.get("skill", "")
                tip = item.get("tip", "")

                message_parts.append(f"{skill}: {tip}")

    if suggestions:
        message_parts.extend(["", "Resume Improvement Tips:"])

        for suggestion in suggestions[:5]:
            message_parts.append(f"- {suggestion}")

    message = "\n".join(message_parts)

    email_sent = send_notification_email(
        recipient=user,
        title=RESUME_NOTIFICATION_TITLE,
        message=message,
        link="/resumes/analysis/",
    )

    # Save the in-app notification after the email attempt.
    Notification.objects.create(
        recipient=user,
        title=RESUME_NOTIFICATION_TITLE,
        message=message,
        notification_type="system",
        link="/resumes/analysis/",
    )

    return email_sent