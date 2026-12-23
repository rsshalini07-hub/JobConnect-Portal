from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages

from accounts.models import UserProfile


@login_required
def candidate_dashboard(request):

    profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"role": "candidate"}
    )

    if profile.role == "recruiter":
        messages.error(
            request,
            "Recruiters cannot access the Candidate Dashboard."
        )
        return redirect("recruiters:dashboard")

    if profile.role == "admin":
        messages.error(
            request,
            "Admins cannot access the Candidate Dashboard."
        )
        return redirect("home")

    # Calculate profile completion
    profile_completion = profile.get_profile_completion()

    # Check whether candidate has uploaded a resume
    has_resume = hasattr(request.user, "resume")

    context = {
        "user": request.user,
        "profile": profile,
        "profile_completion": profile_completion,
        "has_resume": has_resume,
    }

    return render(
        request,
        "candidates/dashboard.html",
        context
    )