import logging
import re
from html import escape
from urllib.parse import urljoin

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def get_email_link(link):
    """Convert relative links into complete website URLs."""

    if not link:
        return ""

    if link.startswith(("http://", "https://")):
        return link

    site_url = getattr(
        settings,
        "JOBCONNECT_SITE_URL",
        "http://127.0.0.1:8000"
    ).rstrip("/") + "/"

    return urljoin(site_url, link.lstrip("/"))


def get_job_from_link(link):
    """Find a job using its ID from a job detail URL."""

    if not link:
        return None

    match = re.search(r"/jobs/(\d+)/?$", link)

    if not match:
        return None

    try:
        from jobs.models import Job

        return Job.objects.filter(
            id=int(match.group(1))
        ).first()

    except Exception:
        logger.exception("Unable to retrieve job details for email.")
        return None


def build_job_email(job, recipient_name, email_link):
    """Create a premium job opportunity email."""

    job_title = escape(job.title)
    company = escape(job.company_name)
    location = escape(job.location)
    job_type = escape(job.get_job_type_display())
    experience = escape(job.get_experience_display())
    salary = escape(job.salary.strip() if job.salary else "Not specified")
    category = escape(job.get_category_display())

    safe_link = escape(email_link, quote=True)
    safe_name = escape(recipient_name)

    subject = f"New Job Opportunity: {job.title} | JobConnect"

    plain_message = f"""
Hello {recipient_name},

A new job opportunity is waiting for you!

JOB TITLE: {job.title}
COMPANY: {job.company_name}
LOCATION: {job.location}
JOB TYPE: {job_type}
EXPERIENCE: {job.experience}
SALARY: {job.salary or 'Not specified'}
CATEGORY: {job.category}

View Job Details:
{email_link}

Your career journey starts here.

Regards,
JobConnect Team
"""

    html_message = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>New Job Opportunity - JobConnect</title>
</head>

<body style="
    margin:0;
    padding:0;
    background-color:#f1f5fb;
    font-family:Arial,Helvetica,sans-serif;
">

<table width="100%" cellpadding="0" cellspacing="0"
       style="background-color:#f1f5fb;padding:35px 12px;">

<tr>
<td align="center">

<table width="100%" cellpadding="0" cellspacing="0"
       style="
           max-width:620px;
           background:#ffffff;
           border-radius:18px;
           overflow:hidden;
           box-shadow:0 8px 30px rgba(30,55,100,0.10);
       ">

<!-- BRAND HEADER -->
<tr>
<td style="
    background:linear-gradient(120deg,#172b69,#3155d9,#6579ed);
    padding:30px 25px;
    text-align:center;
">

    <div style="
        color:#ffffff;
        font-size:27px;
        font-weight:800;
        letter-spacing:1px;
    ">
        JOB<span style="color:#b9c8ff;">CONNECT</span>
    </div>

    <p style="
        color:#e2eaff;
        font-size:12px;
        letter-spacing:2px;
        margin:9px 0 0;
    ">
        YOUR CAREER. YOUR FUTURE.
    </p>

</td>
</tr>

<!-- HERO -->
<tr>
<td style="padding:35px 30px 20px;text-align:center;">

    <div style="font-size:38px;">🚀</div>

    <h1 style="
        color:#243b80;
        font-size:25px;
        margin:15px 0 10px;
    ">
        A New Opportunity Awaits You!
    </h1>

    <p style="
        color:#71809b;
        font-size:14px;
        line-height:1.7;
        margin:0;
    ">
        Hello <strong>{safe_name}</strong>,<br>
        We found a new job opportunity that you might be interested in.
    </p>

</td>
</tr>

<!-- JOB TITLE CARD -->
<tr>
<td style="padding:15px 30px 5px;">

    <table width="100%" cellpadding="0" cellspacing="0"
           style="
               background:#f3f6ff;
               border:1px solid #e0e7ff;
               border-radius:13px;
           ">

        <tr>
        <td style="padding:23px;">

            <p style="
                color:#71809b;
                font-size:11px;
                font-weight:bold;
                letter-spacing:1.3px;
                margin:0 0 9px;
            ">
                JOB POSITION
            </p>

            <h2 style="
                color:#263f91;
                font-size:23px;
                margin:0;
                line-height:1.4;
            ">
                {job_title}
            </h2>

            <p style="
                color:#536582;
                font-size:14px;
                margin:10px 0 0;
            ">
                🏢 {company}
            </p>

        </td>
        </tr>

    </table>

</td>
</tr>

<!-- JOB DETAILS -->
<tr>
<td style="padding:20px 30px 10px;">

    <h3 style="
        color:#263b7e;
        font-size:16px;
        margin:0 0 16px;
    ">
        Job Information
    </h3>

    <table width="100%" cellpadding="0" cellspacing="0">

        <tr>
            <td width="50%" style="padding:8px 5px;">
                <div style="
                    background:#f8faff;
                    border:1px solid #e8edf7;
                    border-radius:10px;
                    padding:15px;
                ">
                    <div style="font-size:20px;">📍</div>
                    <p style="color:#8995aa;font-size:11px;margin:8px 0 5px;">
                        LOCATION
                    </p>
                    <strong style="color:#34446d;font-size:13px;">
                        {location}
                    </strong>
                </div>
            </td>

            <td width="50%" style="padding:8px 5px;">
                <div style="
                    background:#f8faff;
                    border:1px solid #e8edf7;
                    border-radius:10px;
                    padding:15px;
                ">
                    <div style="font-size:20px;">💼</div>
                    <p style="color:#8995aa;font-size:11px;margin:8px 0 5px;">
                        JOB TYPE
                    </p>
                    <strong style="color:#34446d;font-size:13px;">
                        {job_type}
                    </strong>
                </div>
            </td>
        </tr>

        <tr>
            <td width="50%" style="padding:8px 5px;">
                <div style="
                    background:#f8faff;
                    border:1px solid #e8edf7;
                    border-radius:10px;
                    padding:15px;
                ">
                    <div style="font-size:20px;">🎓</div>
                    <p style="color:#8995aa;font-size:11px;margin:8px 0 5px;">
                        EXPERIENCE
                    </p>
                    <strong style="color:#34446d;font-size:13px;">
                        {experience}
                    </strong>
                </div>
            </td>

            <td width="50%" style="padding:8px 5px;">
                <div style="
                    background:#f8faff;
                    border:1px solid #e8edf7;
                    border-radius:10px;
                    padding:15px;
                ">
                    <div style="font-size:20px;">💰</div>
                    <p style="color:#8995aa;font-size:11px;margin:8px 0 5px;">
                        SALARY
                    </p>
                    <strong style="color:#34446d;font-size:13px;">
                        {salary}
                    </strong>
                </div>
            </td>
        </tr>

    </table>

    <div style="
        margin-top:12px;
        background:#f8faff;
        border:1px solid #e8edf7;
        border-radius:10px;
        padding:15px;
    ">
        <span style="font-size:18px;">📂</span>
        <span style="color:#8995aa;font-size:11px;margin-left:8px;">
            JOB CATEGORY
        </span>
        <strong style="
            color:#34446d;
            font-size:13px;
            display:block;
            margin-top:8px;
        ">
            {category}
        </strong>
    </div>

</td>
</tr>

<!-- CTA BUTTON -->
<tr>
<td align="center" style="padding:30px 25px 35px;">

    <a href="{safe_link}"
       style="
           display:inline-block;
           background:#3155d9;
           color:#ffffff;
           text-decoration:none;
           font-size:14px;
           font-weight:bold;
           letter-spacing:.5px;
           padding:16px 35px;
           border-radius:9px;
       ">
        VIEW JOB DETAILS &nbsp; →
    </a>

    <p style="
        color:#929db0;
        font-size:11px;
        line-height:1.6;
        margin:17px 0 0;
    ">
        Explore this opportunity and take the next step<br>
        in your professional journey.
    </p>

</td>
</tr>

<!-- FOOTER -->
<tr>
<td style="
    background:#172b69;
    padding:27px 20px;
    text-align:center;
">

    <div style="
        color:#ffffff;
        font-size:18px;
        font-weight:bold;
        letter-spacing:1px;
    ">
        JOBCONNECT
    </div>

    <p style="
        color:#d5defa;
        font-size:12px;
        margin:10px 0;
    ">
        Your career journey starts here. 💙
    </p>

    <p style="
        color:#aab9e5;
        font-size:11px;
        line-height:1.7;
        margin:0;
    ">
        This is an automated notification from JobConnect.<br>
        Please do not reply to this email.
    </p>

    <p style="
        color:#899dcc;
        font-size:10px;
        margin:15px 0 0;
    ">
        © 2026 JobConnect. All rights reserved.
    </p>

</td>
</tr>

</table>

</td>
</tr>
</table>

</body>
</html>
"""

    return subject, plain_message.strip(), html_message


def build_general_email(recipient_name, title, message, email_link):
    """Branded email for non-job notifications."""

    safe_name = escape(recipient_name)
    safe_title = escape(title)
    safe_message = escape(message).replace("\n", "<br>")

    safe_link = escape(email_link, quote=True)

    subject = f"JobConnect - {title}"

    plain_message = (
        f"Hello {recipient_name},\n\n"
        f"{message}\n\n"
    )

    if email_link:
        plain_message += f"View Details:\n{email_link}\n\n"

    plain_message += (
        "Regards,\n"
        "JobConnect Team\n\n"
        "Your career journey starts here."
    )

    button_html = ""

    if email_link:
        button_html = f"""
        <p style="text-align:center;margin:30px 0;">
            <a href="{safe_link}"
               style="
                   display:inline-block;
                   background:#3155d9;
                   color:#ffffff;
                   text-decoration:none;
                   padding:15px 30px;
                   border-radius:8px;
                   font-weight:bold;
                   font-size:14px;
               ">
                VIEW DETAILS →
            </a>
        </p>
        """

    html_message = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>

    <body style="
        margin:0;
        padding:30px 12px;
        background:#f1f5fb;
        font-family:Arial,Helvetica,sans-serif;
    ">

    <table width="100%" cellpadding="0" cellspacing="0">
    <tr>
    <td align="center">

    <table width="100%" cellpadding="0" cellspacing="0"
           style="
               max-width:600px;
               background:#ffffff;
               border-radius:16px;
               overflow:hidden;
           ">

        <tr>
            <td style="
                background:#243b80;
                padding:27px;
                text-align:center;
            ">
                <h1 style="
                    color:white;
                    margin:0;
                    font-size:25px;
                    letter-spacing:1px;
                ">
                    JOBCONNECT
                </h1>
                <p style="color:#dbe5ff;font-size:12px;margin:8px 0 0;">
                    YOUR CAREER. YOUR FUTURE.
                </p>
            </td>
        </tr>

        <tr>
            <td style="padding:35px 30px;">

                <h2 style="
                    color:#263f91;
                    font-size:23px;
                    margin:0 0 20px;
                ">
                    {safe_title}
                </h2>

                <p style="color:#526078;font-size:14px;line-height:1.8;">
                    Hello <strong>{safe_name}</strong>,
                </p>

                <div style="
                    background:#f4f7ff;
                    border-left:4px solid #3155d9;
                    border-radius:8px;
                    padding:20px;
                    color:#526078;
                    font-size:14px;
                    line-height:1.8;
                ">
                    {safe_message}
                </div>

                {button_html}

                <p style="
                    color:#8995aa;
                    font-size:13px;
                    text-align:center;
                    margin-top:30px;
                ">
                    Your career journey starts here. 💙
                </p>

            </td>
        </tr>

        <tr>
            <td style="
                background:#172b69;
                padding:23px;
                text-align:center;
                color:#d5defa;
                font-size:11px;
                line-height:1.8;
            ">
                <strong style="font-size:16px;color:white;">
                    JOBCONNECT
                </strong>
                <br>
                This is an automated notification.
                <br>
                © 2026 JobConnect. All rights reserved.
            </td>
        </tr>

    </table>

    </td>
    </tr>
    </table>

    </body>
    </html>
    """

    return subject, plain_message.strip(), html_message


def send_notification_email(recipient, title, message, link=""):

    if not getattr(settings, "EMAIL_NOTIFICATIONS_ENABLED", False):
        return False

    recipient_email = (recipient.email or "").strip()

    if not recipient_email:
        logger.warning(
            "Email not sent. User %s has no email address.",
            recipient.username
        )
        return False

    recipient_name = recipient.get_full_name() or recipient.username

    email_link = get_email_link(link)

    try:
        job = get_job_from_link(link)

        if job and title == "New Job Opportunity":
            subject, plain_message, html_message = build_job_email(
                job,
                recipient_name,
                email_link
            )
        else:
            subject, plain_message, html_message = build_general_email(
                recipient_name,
                title,
                message,
                email_link
            )

        sent = send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=False,
            html_message=html_message,
        )

        return sent == 1

    except Exception:
        logger.exception(
            "Failed to send notification email to %s",
            recipient_email
        )
        return False