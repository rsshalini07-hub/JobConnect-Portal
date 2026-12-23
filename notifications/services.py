from .models import Notification
from .email_service import send_notification_email


def create_notification(
    recipient,
    title,
    message,
    notification_type="system",
    link="",
    send_email=True
):
    # Create in-app notification
    notification = Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        notification_type=notification_type,
        link=link
    )

    # Send Gmail notification
    if send_email:
        send_notification_email(
            recipient=recipient,
            title=title,
            message=message,
            link=link
        )

    return notification