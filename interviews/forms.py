from django import forms
from django.utils import timezone
from .models import Interview, InterviewRescheduleRequest


class InterviewForm(forms.ModelForm):

    scheduled_at = forms.DateTimeField(
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"},
            format="%Y-%m-%dT%H:%M"
        )
    )

    class Meta:
        model = Interview
        fields = [
            "interview_round",
            "scheduled_at",
            "mode",
            "meeting_link",
            "location",
            "interviewer_name",
            "instructions",
            "notes",
        ]

        widgets = {
            "instructions": forms.Textarea(attrs={"rows": 4}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_scheduled_at(self):
        scheduled_at = self.cleaned_data["scheduled_at"]

        if scheduled_at <= timezone.now():
            raise forms.ValidationError(
                "Interview date and time must be in the future."
            )

        return scheduled_at

    def clean(self):
        cleaned_data = super().clean()

        mode = cleaned_data.get("mode")
        meeting_link = cleaned_data.get("meeting_link")
        location = cleaned_data.get("location")

        if mode == "Online" and not meeting_link:
            self.add_error(
                "meeting_link",
                "Meeting link is required for online interviews."
            )

        if mode == "Offline" and not location:
            self.add_error(
                "location",
                "Interview location is required for offline interviews."
            )

        return cleaned_data


class RescheduleRequestForm(forms.ModelForm):

    requested_at = forms.DateTimeField(
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"},
            format="%Y-%m-%dT%H:%M"
        )
    )

    class Meta:
        model = InterviewRescheduleRequest
        fields = ["requested_at", "reason"]

        widgets = {
            "reason": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_requested_at(self):
        requested_at = self.cleaned_data["requested_at"]

        if requested_at <= timezone.now():
            raise forms.ValidationError(
                "Requested date and time must be in the future."
            )

        return requested_at


class InterviewFeedbackForm(forms.ModelForm):

    class Meta:
        model = Interview
        fields = [
            "status",
            "result",
            "technical_rating",
            "communication_rating",
            "problem_solving_rating",
            "overall_rating",
            "feedback",
        ]

        widgets = {
            "feedback": forms.Textarea(attrs={"rows": 5}),
        }

    def clean(self):
        cleaned_data = super().clean()

        status = cleaned_data.get("status")
        ratings = [
            cleaned_data.get("technical_rating"),
            cleaned_data.get("communication_rating"),
            cleaned_data.get("problem_solving_rating"),
            cleaned_data.get("overall_rating"),
        ]

        for field_name in [
            "technical_rating",
            "communication_rating",
            "problem_solving_rating",
            "overall_rating",
        ]:
            value = cleaned_data.get(field_name)

            if value is not None and not 1 <= value <= 5:
                self.add_error(
                    field_name,
                    "Rating must be between 1 and 5."
                )

        if status == "Completed" and any(value is None for value in ratings):
            raise forms.ValidationError(
                "Please provide all four ratings before completing the interview."
            )

        return cleaned_data