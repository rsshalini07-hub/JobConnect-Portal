from django.urls import path
from candidates import views

app_name = "candidates"

urlpatterns = [
    path(
        "dashboard/",
        views.candidate_dashboard,
        name="dashboard"
    ),
]