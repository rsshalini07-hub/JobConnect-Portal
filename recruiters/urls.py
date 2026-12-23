from django.urls import path
from . import views

app_name = "recruiters"

urlpatterns = [
    path(
        "dashboard/",
        views.recruiter_dashboard,
        name="dashboard"
    ),

    path(
        "company-verification/",
        views.company_verification,
        name="company_verification"
    ),
]