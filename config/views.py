from django.shortcuts import render
from jobs.models import Job


def home(request):
    latest_jobs = Job.objects.filter(
        is_active=True
    ).order_by("-created_at")[:3]

    return render(request, "home.html", {
        "latest_jobs": latest_jobs
    })