from django.urls import path
from . import views
from . import recommendation_views

app_name = "jobs"

urlpatterns = [
    path("", views.job_list, name="job_list"),

    # AI Job Recommendations
    path(
        "recommendations/",
        recommendation_views.recommended_jobs,
        name="recommendations"
    ),

    # Job Details and Management
    path("<int:job_id>/", views.job_detail, name="job_detail"),
    path("post/", views.post_job, name="post_job"),
    path("my-postings/", views.recruiter_jobs, name="recruiter_jobs"),

    path(
        "<int:job_id>/toggle-status/",
        views.toggle_job_status,
        name="toggle_job_status"
    ),

    path(
        "<int:job_id>/edit/",
        views.edit_job,
        name="edit_job"
    ),

    path(
        "<int:job_id>/delete/",
        views.delete_job,
        name="delete_job"
    ),

    # Saved Jobs
    path(
        "<int:job_id>/save/",
        views.save_job,
        name="save_job"
    ),

    path(
        "<int:job_id>/unsave/",
        views.unsave_job,
        name="unsave_job"
    ),

    path(
        "saved/",
        views.saved_jobs,
        name="saved_jobs"
    ),

    # Job Applications
    path(
        "<int:job_id>/apply/",
        views.apply_job,
        name="apply_job"
    ),

    path(
        "applications/",
        views.my_applications,
        name="my_applications"
    ),

    path(
        "<int:job_id>/applicants/",
        views.recruiter_applicants,
        name="recruiter_applicants"
    ),

    path(
        "application/<int:application_id>/status/",
        views.update_application_status,
        name="update_application_status"
    ),

    # Secure Candidate Resume View / Download
    path(
        "application/<int:application_id>/resume/",
        views.application_resume,
        name="application_resume"
    ),
]