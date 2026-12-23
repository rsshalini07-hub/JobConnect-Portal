from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect

from .services import generate_response


def get_user_role(user):
    """Identify the logged-in user's role."""

    if not user.is_authenticated:
        return "guest"

    if user.is_superuser or user.is_staff:
        return "admin"

    try:
        return user.profile.role.lower()
    except Exception:
        return "guest"


def get_role_response(message, role):
    """Generate responses based on the logged-in user's role."""

    message = message.lower().strip()

    # Dashboard
    if any(word in message for word in [
        "dashboard",
        "my dashboard",
        "where can i find my details"
    ]):

        if role == "admin":
            return (
                "Welcome, Admin! You can use the Admin Dashboard "
                "to manage users, recruiters, job postings, applications "
                "and platform activities."
            )

        if role == "recruiter":
            return (
                "Welcome, Recruiter! Open your Recruiter Dashboard "
                "to manage your company profile, post jobs, view candidate "
                "applications and manage recruitment activities."
            )

        if role == "candidate":
            return (
                "Welcome! Open your Candidate Dashboard to manage your "
                "profile, upload your resume, browse jobs, track applications "
                "and view saved jobs."
            )

        return "Please log in to access your JobConnect dashboard."

    # Job Offers
    if any(word in message for word in [
        "offer",
        "offers",
        "offer letter",
        "job offer",
        "job offers"
    ]):

        if role == "admin":
            return (
                "As an admin, you can monitor platform recruitment "
                "and offer-related activities through the Admin Dashboard."
            )

        if role == "recruiter":
            return (
                "As a recruiter, you can manage your recruitment activities "
                "and review candidate progress through your Recruiter Dashboard. "
                "Offer-related updates should be checked through the available "
                "recruitment and notification features."
            )

        if role == "candidate":
            return (
                "You can check your job offer updates through your "
                "Candidate Dashboard and Notifications section. "
                "Check your registered email for important updates."
            )

        return "Please log in to check your JobConnect account updates."

    # Resume
    if any(word in message for word in [
        "resume",
        "cv"
    ]):

        if role == "recruiter":
            return (
                "As a recruiter, you can review candidate resumes "
                "through the applications received for your job postings."
            )

        if role == "admin":
            return (
                "As an admin, you can manage platform activities and "
                "review candidate-related information through the Admin Dashboard."
            )

    # Application tracking and management
    if any(word in message for word in [
        "application",
        "applications",
        "applicant",
        "applicants"
    ]):

        if role == "recruiter":
            return (
                "As a recruiter, open your Recruiter Dashboard to view "
                "applications received for your job postings and manage candidates."
            )

        if role == "admin":
            return (
                "As an admin, you can monitor platform applications "
                "and recruitment activities through the Admin Dashboard."
            )

    return None


def chat_page(request):
    return render(request, "chatbot/chat.html")


@require_POST
@csrf_protect
def chat_reply(request):

    message = request.POST.get("message", "").strip()

    if not message:
        return JsonResponse({
            "success": False,
            "reply": "Please enter a message."
        }, status=400)

    if len(message) > 500:
        return JsonResponse({
            "success": False,
            "reply": "Your message is too long. Please keep it under 500 characters."
        }, status=400)

    try:
        role = get_user_role(request.user)

        reply = get_role_response(message, role)

        if reply is None:
            reply = generate_response(message)

        return JsonResponse({
            "success": True,
            "reply": reply
        })

    except Exception:
        return JsonResponse({
            "success": False,
            "reply": "Something went wrong. Please try again."
        }, status=500)