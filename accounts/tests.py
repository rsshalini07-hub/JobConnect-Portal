from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import UserProfile
from notifications.models import Notification


class BirthdayAutomationTests(TestCase):

    def setUp(self):
        today = timezone.localdate()

        self.user = User.objects.create_user(
            username="birthday_candidate",
            first_name="Shalini",
            last_name="Test",
            email="birthday@example.com",
            password="TestPassword@123",
        )

        self.profile = UserProfile.objects.create(
            user=self.user,
            role="candidate",
            birthday=date(2000, today.month, today.day),
        )

    @patch(
        "accounts.management.commands.send_birthday_wishes.send_notification_email"
    )
    def test_birthday_email_is_sent(self, mock_email):
        mock_email.return_value = True

        call_command("send_birthday_wishes")

        mock_email.assert_called_once()

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.user,
                title="Happy Birthday from JobConnect!",
            ).exists()
        )

    @patch(
        "accounts.management.commands.send_birthday_wishes.send_notification_email"
    )
    def test_email_is_not_sent_when_birthday_is_not_today(self, mock_email):
        today = timezone.localdate()

        self.profile.birthday = date(
            2000,
            today.month % 12 + 1,
            15,
        )
        self.profile.save()

        call_command("send_birthday_wishes")

        mock_email.assert_not_called()

        self.assertEqual(
            Notification.objects.filter(recipient=self.user).count(),
            0,
        )

    @patch(
        "accounts.management.commands.send_birthday_wishes.send_notification_email"
    )
    def test_duplicate_birthday_email_is_prevented(self, mock_email):
        Notification.objects.create(
            recipient=self.user,
            title="Happy Birthday from JobConnect!",
            message="Birthday wish already sent.",
            notification_type="system",
        )

        call_command("send_birthday_wishes")

        mock_email.assert_not_called()

        self.assertEqual(
            Notification.objects.filter(
                recipient=self.user,
                title="Happy Birthday from JobConnect!",
            ).count(),
            1,
        )

    @patch(
        "accounts.management.commands.send_birthday_wishes.send_notification_email"
    )
    def test_notification_is_not_created_when_email_fails(self, mock_email):
        mock_email.return_value = False

        call_command("send_birthday_wishes")

        mock_email.assert_called_once()

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.user,
                title="Happy Birthday from JobConnect!",
            ).exists()
        )

    @patch(
        "accounts.management.commands.send_birthday_wishes.send_notification_email"
    )
    def test_dry_run_does_not_send_email(self, mock_email):
        call_command("send_birthday_wishes", "--dry-run")

        mock_email.assert_not_called()

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.user,
                title="Happy Birthday from JobConnect!",
            ).exists()
        )


class ProfileCompletionReminderTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="profile_candidate",
            first_name="Test",
            last_name="Candidate",
            email="profile@example.com",
            password="TestPassword@123",
        )

        self.profile = UserProfile.objects.create(
            user=self.user,
            role="candidate",
        )

    @patch(
        "accounts.management.commands.send_profile_completion_reminders.send_notification_email"
    )
    def test_reminder_email_and_notification_are_created(self, mock_email):
        mock_email.return_value = True

        call_command("send_profile_completion_reminders")

        mock_email.assert_called_once()

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.user,
                title="Complete Your JobConnect Profile",
            ).exists()
        )

    @patch(
        "accounts.management.commands.send_profile_completion_reminders.send_notification_email"
    )
    def test_completed_profile_is_skipped(self, mock_email):
        self.user.first_name = "Test"
        self.user.last_name = "Candidate"
        self.user.email = "profile@example.com"
        self.user.save()

        self.profile.phone = "9876543210"
        self.profile.birthday = date(2000, 5, 15)
        self.profile.education = "B.E. Computer Science"
        self.profile.skills = "Python, Django, MySQL"
        self.profile.save()

        call_command("send_profile_completion_reminders")

        mock_email.assert_not_called()

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.user,
                title="Complete Your JobConnect Profile",
            ).exists()
        )

    @patch(
        "accounts.management.commands.send_profile_completion_reminders.send_notification_email"
    )
    def test_duplicate_reminder_within_seven_days_is_prevented(
        self,
        mock_email,
    ):
        Notification.objects.create(
            recipient=self.user,
            title="Complete Your JobConnect Profile",
            message="Previous reminder.",
            notification_type="system",
        )

        call_command("send_profile_completion_reminders")

        mock_email.assert_not_called()

        self.assertEqual(
            Notification.objects.filter(
                recipient=self.user,
                title="Complete Your JobConnect Profile",
            ).count(),
            1,
        )

    @patch(
        "accounts.management.commands.send_profile_completion_reminders.send_notification_email"
    )
    def test_notification_is_not_created_when_email_fails(self, mock_email):
        mock_email.return_value = False

        call_command("send_profile_completion_reminders")

        mock_email.assert_called_once()

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.user,
                title="Complete Your JobConnect Profile",
            ).exists()
        )

    @patch(
        "accounts.management.commands.send_profile_completion_reminders.send_notification_email"
    )
    def test_dry_run_does_not_send_email_or_create_notification(
        self,
        mock_email,
    ):
        call_command(
            "send_profile_completion_reminders",
            "--dry-run",
        )

        mock_email.assert_not_called()

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.user,
                title="Complete Your JobConnect Profile",
            ).exists()
        )