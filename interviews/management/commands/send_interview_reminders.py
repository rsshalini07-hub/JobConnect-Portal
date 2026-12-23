from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import F
from django.utils import timezone

from interviews.models import Interview
from notifications.models import Notification
from notifications.email_service import send_notification_email


class Command(BaseCommand):
    help = "Send reminders for interviews scheduled within 24 hours."

    def handle(self, *args, **options):
        now = timezone.now()
        reminder_limit = now + timedelta(hours=24)

        interviews = (
            Interview.objects
            .select_related(
                "application__candidate",
                "application__job",
            )
            .filter(
                scheduled_at__gt=now,
                scheduled_at__lte=reminder_limit,
                status__in=["Scheduled", "Rescheduled"],
            )
            .exclude(reminder_sent_for=F("scheduled_at"))
        )

        sent_count = 0
        failed_count = 0

        for interview in interviews:
            candidate = interview.application.candidate
            job = interview.application.job

            local_time = timezone.localtime(
                interview.scheduled_at
            )

            title = "Interview Reminder"

            message = (
                f"Reminder: Your {interview.interview_round} interview "
                f"for {job.title} is scheduled on "
                f"{local_time:%d %b %Y at %I:%M %p}. "
                f"Please be prepared and attend on time."
            )

            link = f"/interviews/my-interviews/{interview.id}/"

            notification, created = Notification.objects.get_or_create(
                recipient=candidate,
                title=title,
                message=message,
                notification_type="interview",
                link=link,
            )

            email_sent = send_notification_email(
                recipient=candidate,
                title=title,
                message=message,
                link=link,
            )

            if email_sent:
                interview.reminder_sent_for = interview.scheduled_at
                interview.save(update_fields=["reminder_sent_for"])

                sent_count += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Reminder email sent to {candidate.email}"
                    )
                )
            else:
                failed_count += 1

                self.stdout.write(
                    self.style.WARNING(
                        f"Email failed for {candidate.username}. "
                        "Will retry on the next run."
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Reminder process completed. "
                f"Successful: {sent_count}, Failed: {failed_count}"
            )
        )