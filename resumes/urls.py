from django.urls import path
from . import views

app_name = "resumes"

urlpatterns = [
    path(
        "upload/",
        views.resume_upload,
        name="upload"
    ),

    path(
        "analysis/",
        views.resume_analysis,
        name="analysis"
    ),

    path(
        "analysis/download/",
        views.download_analysis_pdf,
        name="download_analysis_pdf"
    ),
]