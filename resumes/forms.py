import os

from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile

from .models import Resume


class ResumeUploadForm(forms.ModelForm):

    class Meta:
        model = Resume
        fields = ["resume_file"]

        widgets = {
            "resume_file": forms.FileInput(
                attrs={
                    "class": "form-control",
                    "accept": ".pdf,application/pdf"
                }
            )
        }

    def clean_resume_file(self):

        resume_file = self.cleaned_data.get("resume_file")

        if not resume_file:
            return resume_file

        extension = os.path.splitext(
            resume_file.name
        )[1].lower()

        if extension != ".pdf":
            raise ValidationError(
                "Only PDF resume files are allowed."
            )

        max_size = 5 * 1024 * 1024

        if resume_file.size > max_size:
            raise ValidationError(
                "Resume file size must not exceed 5 MB."
            )

        # Validate the actual uploaded file content.
        if isinstance(resume_file, UploadedFile):

            try:
                header = resume_file.read(1024)
                resume_file.seek(0)

            except (OSError, ValueError):
                raise ValidationError(
                    "Unable to read the uploaded file."
                )

            if b"%PDF-" not in header:
                raise ValidationError(
                    "The uploaded file is not a valid PDF document."
                )

        return resume_file