import logging
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import UserProfile
from notifications.models import Notification
from notifications.email_service import send_notification_email


logger = logging.getLogger(__name__)


class Command(BaseCommand):

    help = "Send automated profile completion reminders to candidates."

    REMINDER_TITLE = "Complete Your JobConnect Profile"
    COMPLETION_THRESHOLD = 80
    REMINDER_INTERVAL_DAYS = 7

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview eligible users without sending emails.",
        )

    def handle(self, *args, **options):

        dry_run = options["dry_run"]

        cutoff_date = timezone.now() - timedelta(
            days=self.REMINDER_INTERVAL_DAYS
        )

        profiles = (
            UserProfile.objects
            .select_related("user")
            .filter(
                role="candidate",
                user__is_active=True,
            )
            .order_by("user__username")
        )

        total_count = profiles.count()

        sent_count = 0
        skipped_count = 0
        failed_count = 0

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                "JOBCONNECT | Profile Completion Automation"
            )
        )
        self.stdout.write(
            f"Completion threshold: Below {self.COMPLETION_THRESHOLD}%"
        )
        self.stdout.write(
            f"Reminder interval: Every {self.REMINDER_INTERVAL_DAYS} days"
        )
        self.stdout.write("-" * 60)

        for profile in profiles.iterator():

            user = profile.user

            try:
                completion = profile.get_profile_completion()

                if completion >= self.COMPLETION_THRESHOLD:
                    continue

                if not user.email or not user.email.strip():
                    skipped_count += 1

                    self.stdout.write(
                        self.style.WARNING(
                            f"Skipped: {user.username} - Email missing."
                        )
                    )
                    continue

                already_reminded = Notification.objects.filter(
                    recipient=user,
                    title=self.REMINDER_TITLE,
                    created_at__gte=cutoff_date,
                ).exists()

                if already_reminded:
                    skipped_count += 1

                    self.stdout.write(
                        f"Skipped: {user.username} - Reminder sent within 7 days."
                    )
                    continue

                name = (
                    user.first_name.strip()
                    if user.first_name
                    else user.username
                )

                message = (
                    f"Hello {name}, your JobConnect profile is currently "
                    f"{completion}% complete. Complete your profile to "
                    "improve your visibility to recruiters and receive "
                    "better job recommendations. Please update your "
                    "personal details, education, skills and profile photo."
                )

                if dry_run:
                    self.stdout.write(
                        self.style.WARNING(
                            f"[DRY RUN] {user.email} - "
                            f"Profile completion: {completion}%"
                        )
                    )
                    continue

                email_sent = send_notification_email(
                    recipient=user,
                    title=self.REMINDER_TITLE,
                    message=message,
                    link="/accounts/profile/",
                )

                if not email_sent:
                    failed_count += 1

                    logger.error(
                        "Profile reminder email failed for user ID %s",
                        user.pk,
                    )

                    self.stdout.write(
                        self.style.ERROR(
                            f"Email failed: {user.username}"
                        )
                    )
                    continue

                Notification.objects.create(
                    recipient=user,
                    title=self.REMINDER_TITLE,
                    message=message,
                    notification_type="system",
                    link="/accounts/profile/",
                )

                sent_count += 1

                logger.info(
                    "Profile completion reminder sent to user ID %s",
                    user.pk,
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Reminder sent: {user.email} ({completion}%)"
                    )
                )

            except Exception:
                failed_count += 1

                logger.exception(
                    "Profile reminder error for user ID %s",
                    user.pk,
                )

                self.stdout.write(
                    self.style.ERROR(
                        f"Processing failed: {user.username}"
                    )
                )

        self.stdout.write("")
        self.stdout.write("-" * 60)
        self.stdout.write("PROFILE COMPLETION AUTOMATION SUMMARY")
        self.stdout.write(f"Total candidate profiles: {total_count}")
        self.stdout.write(f"Reminders sent          : {sent_count}")
        self.stdout.write(f"Skipped                 : {skipped_count}")
        self.stdout.write(f"Failed                  : {failed_count}")

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "DRY RUN completed. No emails or notifications were sent."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "Profile completion automation process completed."
                )
            )