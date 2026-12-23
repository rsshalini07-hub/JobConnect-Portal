import logging
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Count

from accounts.models import UserProfile
from jobs.models import JobApplication, SavedJob
from notifications.models import Notification
from notifications.email_service import send_notification_email


logger = logging.getLogger(__name__)


class Command(BaseCommand):

    help = "Send weekly job activity reports to candidates."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview reports without sending emails."
        )

    def handle(self, *args, **options):

        now = timezone.now()
        week_start = now - timedelta(days=7)
        dry_run = options["dry_run"]

        title = "Your Weekly JobConnect Activity Report"

        profiles = (
            UserProfile.objects
            .select_related("user")
            .filter(
                role="candidate",
                user__is_active=True
            )
            .order_by("user__username")
        )

        sent = 0
        skipped = 0
        failed = 0

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "JOBCONNECT | WEEKLY ACTIVITY REPORT"
            )
        )
        self.stdout.write(
            f"Report period: {week_start.date()} to {now.date()}"
        )
        self.stdout.write("-" * 55)

        for profile in profiles.iterator():

            user = profile.user

            try:

                if not user.email or not user.email.strip():
                    skipped += 1
                    continue

                already_sent = Notification.objects.filter(
                    recipient=user,
                    title=title,
                    created_at__gte=week_start
                ).exists()

                if already_sent:
                    skipped += 1
                    self.stdout.write(
                        f"Skipped: {user.username} - Report already sent."
                    )
                    continue

                applications = JobApplication.objects.filter(
                    candidate=user,
                    applied_at__gte=week_start
                ).select_related("job")

                saved_jobs = SavedJob.objects.filter(
                    candidate=user,
                    saved_at__gte=week_start
                )

                application_count = applications.count()
                saved_count = saved_jobs.count()

                status_summary = applications.values(
                    "status"
                ).annotate(
                    total=Count("id")
                ).order_by("status")

                status_text = "\n".join(
                    f"{item['status']}: {item['total']}"
                    for item in status_summary
                )

                if not status_text:
                    status_text = "No applications this week."

                recent_companies = list(
                    applications.values_list(
                        "job__company_name",
                        flat=True
                    ).distinct()[:5]
                )

                company_text = (
                    ", ".join(recent_companies)
                    if recent_companies
                    else "No recent applications."
                )

                name = (
                    user.first_name.strip()
                    if user.first_name
                    else user.username
                )

                message = (
                    f"Hello {name},\n\n"
                    "Here is your weekly JobConnect activity summary.\n\n"
                    f"Jobs applied: {application_count}\n"
                    f"Jobs saved: {saved_count}\n\n"
                    f"Application status:\n{status_text}\n\n"
                    f"Recently applied companies: {company_text}\n\n"
                    "Keep exploring opportunities and take the next "
                    "step towards your career goals!\n\n"
                    "Thank you for using JobConnect."
                )

                if dry_run:
                    self.stdout.write(
                        self.style.WARNING(
                            f"[DRY RUN] {user.email} | "
                            f"Applied: {application_count} | "
                            f"Saved: {saved_count}"
                        )
                    )
                    continue

                email_sent = send_notification_email(
                    recipient=user,
                    title=title,
                    message=message,
                    link="/candidate/dashboard/"
                )

                if not email_sent:
                    failed += 1
                    logger.error(
                        "Weekly report email failed for user ID %s",
                        user.pk
                    )
                    continue

                Notification.objects.create(
                    recipient=user,
                    title=title,
                    message=message,
                    notification_type="system",
                    link="/candidate/dashboard/"
                )

                sent += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Report sent: {user.email}"
                    )
                )

            except Exception:
                failed += 1
                logger.exception(
                    "Weekly report failed for user ID %s",
                    user.pk
                )

        self.stdout.write("")
        self.stdout.write("-" * 55)
        self.stdout.write("WEEKLY REPORT SUMMARY")
        self.stdout.write(f"Total candidates: {profiles.count()}")
        self.stdout.write(f"Emails sent: {sent}")
        self.stdout.write(f"Skipped: {skipped}")
        self.stdout.write(f"Failed: {failed}")

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "DRY RUN completed. No emails were sent."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "Weekly report process completed."
                )
            )