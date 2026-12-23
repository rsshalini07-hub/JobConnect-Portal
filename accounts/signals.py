import logging

from django.conf import settings
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.urls import reverse
from django.utils import timezone

from notifications.models import Notification
from notifications.email_service import send_notification_email

logger = logging.getLogger(__name__)


@receiver(user_logged_in)
def send_login_security_alert(sender, request, user, **kwargs):

    try:
        # Only process login through JobConnect login page.
        login_path = reverse('accounts:login')

        if request.path_info != login_path:
            return

        login_time = timezone.localtime()

        ip_address = request.META.get(
            'REMOTE_ADDR',
            'Unknown'
        )

        user_agent = request.META.get(
            'HTTP_USER_AGENT',
            'Unknown device'
        )

        # Keep device information readable.
        if len(user_agent) > 250:
            user_agent = user_agent[:250]

        title = "New Login Security Alert"

        message = (
            "A successful login to your JobConnect account was detected.\n\n"
            f"Date: {login_time.strftime('%d-%m-%Y')}\n"
            f"Time: {login_time.strftime('%I:%M:%S %p')}\n"
            f"IP Address: {ip_address}\n"
            f"Device / Browser: {user_agent}\n\n"
            "If this login was not performed by you, "
            "please secure your account immediately."
        )

        # Create in-app notification.
        Notification.objects.create(
            recipient=user,
            title=title,
            message=message,
            notification_type='system',
            link='/accounts/profile/'
        )

        # Send security alert email.
        email_sent = send_notification_email(
            recipient=user,
            title=title,
            message=message,
            link='/accounts/profile/'
        )

        if email_sent:
            logger.info(
                "Login security alert email sent to %s",
                user.username
            )
        else:
            logger.warning(
                "Login security email was not sent to %s",
                user.username
            )

    except Exception:
        logger.exception(
            "Login security alert failed for user %s",
            user.username
        )