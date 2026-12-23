from django.urls import path
from . import views

app_name = "interviews"

urlpatterns = [

    path(
        "schedule/<int:application_id>/",
        views.schedule_interview,
        name="schedule_interview"
    ),

    path(
        "recruiter/",
        views.recruiter_interviews,
        name="recruiter_interviews"
    ),

    path(
        "candidate/",
        views.candidate_interviews,
        name="candidate_interviews"
    ),

    path(
        "my-interviews/<int:interview_id>/",
        views.interview_detail,
        name="interview_detail"
    ),

    path(
        "edit/<int:interview_id>/",
        views.edit_interview,
        name="edit_interview"
    ),

    path(
        "cancel/<int:interview_id>/",
        views.cancel_interview,
        name="cancel_interview"
    ),

    path(
        "reschedule/<int:interview_id>/",
        views.request_reschedule,
        name="request_reschedule"
    ),

    path(
        "reschedule-requests/<int:request_id>/",
        views.manage_reschedule,
        name="manage_reschedule"
    ),

    path(
        "feedback/<int:interview_id>/",
        views.interview_feedback,
        name="interview_feedback"
    ),
]