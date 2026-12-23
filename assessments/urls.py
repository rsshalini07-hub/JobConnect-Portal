
from django.urls import path

from . import views

app_name = "assessments"

urlpatterns = [

    # Recruiter
    path(
        "recruiter/",
        views.recruiter_assessments,
        name="recruiter_list"
    ),

    path(
        "create/",
        views.create_assessment,
        name="create_assessment"
    ),

    path(
        "recruiter/<int:assessment_id>/questions/add/",
        views.add_question,
        name="add_question"
    ),

    path(
        "recruiter/<int:assessment_id>/results/",
        views.recruiter_results,
        name="recruiter_results"
    ),

    # Candidate
    path(
        "",
        views.candidate_assessments,
        name="candidate_list"
    ),

    path(
        "<int:assessment_id>/",
        views.assessment_detail,
        name="assessment_detail"
    ),

    path(
        "<int:assessment_id>/start/",
        views.start_assessment,
        name="start_assessment"
    ),

    path(
        "<int:assessment_id>/take/",
        views.take_assessment,
        name="take_assessment"
    ),

    path(
        "result/<int:attempt_id>/",
        views.assessment_result,
        name="result"
    ),
]
