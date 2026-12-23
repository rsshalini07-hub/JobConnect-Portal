import logging
from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import UserProfile
from notifications.models import Notification
from notifications.email_service import send_notification_email


logger = logging.getLogger(__name__)


class Command(BaseCommand):

    help = "Send automated birthday wishes to JobConnect users."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Preview birthday recipients without sending emails.",
        )

    def handle(self, *args, **options):

        today = timezone.localdate()
        dry_run = options["dry_run"]

        title = "Happy Birthday from JobConnect!"

        start_datetime = timezone.make_aware(
            datetime.combine(today, time.min)
        )

        end_datetime = timezone.make_aware(
            datetime.combine(today + timedelta(days=1), time.min)
        )

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS("JOBCONNECT | Birthday Automation")
        )
        self.stdout.write(f"Date: {today}")
        self.stdout.write("-" * 55)

        profiles = (
            UserProfile.objects
            .select_related("user")
            .filter(
                birthday__month=today.month,
                birthday__day=today.day,
                user__is_active=True,
            )
            .order_by("user__username")
        )

        sent_count = 0
        skipped_count = 0
        failed_count = 0

        total_count = profiles.count()

        if total_count == 0:
            self.stdout.write(
                self.style.WARNING(
                    "No users have birthdays today."
                )
            )

        for profile in profiles.iterator():

            user = profile.user

            try:
                if not user.email or not user.email.strip():
                    skipped_count += 1
                    self.stdout.write(
                        self.style.WARNING(
                            f"Skipped: {user.username} - Email missing."
                        )
                    )
                    continue

                already_sent = Notification.objects.filter(
                    recipient=user,
                    title=title,
                    created_at__gte=start_datetime,
                    created_at__lt=end_datetime,
                ).exists()

                if already_sent:
                    skipped_count += 1
                    self.stdout.write(
                        f"Skipped: {user.username} - Already processed today."
                    )
                    continue

                name = user.first_name.strip() if user.first_name else user.username

                message = (
                    f"Happy Birthday, {name}! "
                    "Wishing you a wonderful year filled with happiness, "
                    "new opportunities, professional growth, and success. "
                    "Thank you for being a valued member of JobConnect. "
                    "Have a fantastic birthday!"
                )

                if dry_run:
                    self.stdout.write(
                        self.style.WARNING(
                            f"[DRY RUN] Birthday email prepared for {user.email}"
                        )
                    )
                    continue

                email_sent = send_notification_email(
                    recipient=user,
                    title=title,
                    message=message,
                    link="/accounts/profile/",
                )

                if not email_sent:
                    failed_count += 1
                    logger.error(
                        "Birthday email failed for user ID %s",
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
                    title=title,
                    message=message,
                    notification_type="system",
                    link="/accounts/profile/",
                )

                sent_count += 1

                logger.info(
                    "Birthday email sent successfully to user ID %s",
                    user.pk,
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Birthday email sent: {user.email}"
                    )
                )

            except Exception:
                failed_count += 1
                logger.exception(
                    "Birthday automation error for user ID %s",
                    user.pk,
                )
                self.stdout.write(
                    self.style.ERROR(
                        f"Processing failed: {user.username}"
                    )
                )

        self.stdout.write("")
        self.stdout.write("-" * 55)
        self.stdout.write("BIRTHDAY AUTOMATION SUMMARY")
        self.stdout.write(f"Total birthday users : {total_count}")
        self.stdout.write(f"Emails sent          : {sent_count}")
        self.stdout.write(f"Skipped              : {skipped_count}")
        self.stdout.write(f"Failed               : {failed_count}")

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "DRY RUN completed. No emails were sent."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "Birthday automation process completed."
                )
            )