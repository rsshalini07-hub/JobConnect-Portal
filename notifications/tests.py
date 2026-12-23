
from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from .models import Notification
from .services import create_notification


class NotificationServiceTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="candidate1",
            email="candidate1@example.com",
            password="Test@12345"
        )

    @patch("notifications.services.send_notification_email")
    def test_create_notification(self, mock_email):
        notification = create_notification(
            recipient=self.user,
            title="Test Notification",
            message="This is a test notification.",
            notification_type="system",
            link="/"
        )

        self.assertTrue(
            Notification.objects.filter(id=notification.id).exists()
        )
        self.assertEqual(notification.recipient, self.user)
        self.assertFalse(notification.is_read)
        mock_email.assert_called_once()

    @patch("notifications.services.send_notification_email")
    def test_create_notification_without_email(self, mock_email):
        notification = create_notification(
            recipient=self.user,
            title="Test Notification",
            message="Testing without email.",
            send_email=False
        )

        self.assertTrue(
            Notification.objects.filter(id=notification.id).exists()
        )
        mock_email.assert_not_called()


class NotificationViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="candidate1",
            email="candidate1@example.com",
            password="Test@12345"
        )

        self.other_user = User.objects.create_user(
            username="candidate2",
            email="candidate2@example.com",
            password="Test@12345"
        )

        self.notification = Notification.objects.create(
            recipient=self.user,
            title="New Job Opportunity",
            message="A new Python Developer job is available.",
            notification_type="job",
            link="/jobs/"
        )

    def test_notification_list_requires_login(self):
        response = self.client.get(
            reverse("notifications:list")
        )

        self.assertEqual(response.status_code, 302)

    def test_notification_list_displays_user_notifications(self):
        self.client.login(
            username="candidate1",
            password="Test@12345"
        )

        response = self.client.get(
            reverse("notifications:list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "New Job Opportunity")
        self.assertEqual(response.context["unread_count"], 1)

    def test_mark_notification_as_read(self):
        self.client.login(
            username="candidate1",
            password="Test@12345"
        )

        response = self.client.post(
            reverse(
                "notifications:mark_as_read",
                args=[self.notification.id]
            )
        )

        self.notification.refresh_from_db()

        self.assertTrue(self.notification.is_read)
        self.assertEqual(response.status_code, 302)

    def test_mark_all_notifications_as_read(self):
        Notification.objects.create(
            recipient=self.user,
            title="Another Notification",
            message="Testing mark all as read."
        )

        self.client.login(
            username="candidate1",
            password="Test@12345"
        )

        response = self.client.post(
            reverse("notifications:mark_all_as_read")
        )

        self.assertEqual(response.status_code, 302)

        unread_count = Notification.objects.filter(
            recipient=self.user,
            is_read=False
        ).count()

        self.assertEqual(unread_count, 0)

    def test_delete_notification(self):
        self.client.login(
            username="candidate1",
            password="Test@12345"
        )

        response = self.client.post(
            reverse(
                "notifications:delete",
                args=[self.notification.id]
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            Notification.objects.filter(
                id=self.notification.id
            ).exists()
        )

    def test_user_cannot_access_another_users_notification(self):
        self.client.login(
            username="candidate2",
            password="Test@12345"
        )

        response = self.client.post(
            reverse(
                "notifications:mark_as_read",
                args=[self.notification.id]
            )
        )

        self.assertEqual(response.status_code, 404)

        self.notification.refresh_from_db()
        self.assertFalse(self.notification.is_read)
