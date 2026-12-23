from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from jobs.models import Job, JobApplication
from interviews.models import Interview
from notifications.models import Notification


class InterviewReminderCommandTests(TestCase):

    def setUp(self):
        self.recruiter = User.objects.create_user(
            username="test_recruiter",
            email="recruiter@example.com",
            password="Test@12345"
        )

        self.candidate = User.objects.create_user(
            username="test_candidate",
            email="candidate@example.com",
            password="Test@12345"
        )

        self.job = Job.objects.create(
            title="Python Developer",
            company_name="Test Company",
            category="Software Development",
            location="Madurai",
            job_type="Full Time",
            experience="Fresher",
            description="Python developer job",
            recruiter=self.recruiter
        )

        self.application = JobApplication.objects.create(
            candidate=self.candidate,
            job=self.job
        )

    def create_interview(self, scheduled_at, status="Scheduled"):
        return Interview.objects.create(
            application=self.application,
            recruiter=self.recruiter,
            interview_round="Technical",
            scheduled_at=scheduled_at,
            status=status
        )

    @patch(
        "interviews.management.commands."
        "send_interview_reminders.send_notification_email",
        return_value=True
    )
    def test_sends_reminder_within_24_hours(self, mock_email):
        interview = self.create_interview(
            timezone.now() + timedelta(hours=12)
        )

        call_command(
            "send_interview_reminders",
            stdout=StringIO()
        )

        interview.refresh_from_db()

        mock_email.assert_called_once()

        self.assertEqual(
            interview.reminder_sent_for,
            interview.scheduled_at
        )

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.candidate,
                title="Interview Reminder"
            ).exists()
        )

    @patch(
        "interviews.management.commands."
        "send_interview_reminders.send_notification_email"
    )
    def test_does_not_send_reminder_beyond_24_hours(self, mock_email):
        self.create_interview(
            timezone.now() + timedelta(hours=48)
        )

        call_command(
            "send_interview_reminders",
            stdout=StringIO()
        )

        mock_email.assert_not_called()

    @patch(
        "interviews.management.commands."
        "send_interview_reminders.send_notification_email"
    )
    def test_does_not_send_duplicate_reminder(self, mock_email):
        interview = self.create_interview(
            timezone.now() + timedelta(hours=12)
        )

        interview.reminder_sent_for = interview.scheduled_at
        interview.save(update_fields=["reminder_sent_for"])

        call_command(
            "send_interview_reminders",
            stdout=StringIO()
        )

        mock_email.assert_not_called()

    @patch(
        "interviews.management.commands."
        "send_interview_reminders.send_notification_email"
    )
    def test_does_not_send_reminder_for_cancelled_interview(
        self, mock_email
    ):
        self.create_interview(
            timezone.now() + timedelta(hours=12),
            status="Cancelled"
        )

        call_command(
            "send_interview_reminders",
            stdout=StringIO()
        )

        mock_email.assert_not_called()

    @patch(
        "interviews.management.commands."
        "send_interview_reminders.send_notification_email",
        return_value=False
    )
    def test_does_not_mark_reminder_sent_when_email_fails(
        self, mock_email
    ):
        interview = self.create_interview(
            timezone.now() + timedelta(hours=12)
        )

        call_command(
            "send_interview_reminders",
            stdout=StringIO()
        )

        interview.refresh_from_db()

        self.assertIsNone(interview.reminder_sent_for)
        mock_email.assert_called_once()