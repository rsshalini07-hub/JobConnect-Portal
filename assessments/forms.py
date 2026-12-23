
from django import forms

from jobs.models import Job
from .models import Assessment, AssessmentQuestion


class AssessmentForm(forms.ModelForm):

    class Meta:
        model = Assessment

        fields = [
            "title",
            "description",
            "job",
            "duration_minutes",
            "start_at",
            "end_at",
            "is_active",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter assessment title"
            }),

            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Enter assessment description"
            }),

            "job": forms.Select(attrs={
                "class": "form-control"
            }),

            "duration_minutes": forms.NumberInput(attrs={
                "class": "form-control",
                "min": 1,
                "max": 180
            }),

            "start_at": forms.DateTimeInput(
                attrs={
                    "class": "form-control",
                    "type": "datetime-local"
                },
                format="%Y-%m-%dT%H:%M"
            ),

            "end_at": forms.DateTimeInput(
                attrs={
                    "class": "form-control",
                    "type": "datetime-local"
                },
                format="%Y-%m-%dT%H:%M"
            ),

            "is_active": forms.CheckboxInput(attrs={
                "class": "form-check-input"
            }),
        }

    def __init__(self, *args, recruiter=None, **kwargs):
        super().__init__(*args, **kwargs)

        if recruiter:
            self.fields["job"].queryset = Job.objects.filter(
                recruiter=recruiter
            )

        self.fields["duration_minutes"].min_value = 1
        self.fields["duration_minutes"].max_value = 180

        self.fields["start_at"].required = False
        self.fields["end_at"].required = False

    def clean(self):
        cleaned_data = super().clean()

        start_at = cleaned_data.get("start_at")
        end_at = cleaned_data.get("end_at")

        if start_at and end_at and end_at <= start_at:
            raise forms.ValidationError(
                "End time must be later than start time."
            )

        return cleaned_data


class AssessmentQuestionForm(forms.ModelForm):

    option_a = forms.CharField(
        max_length=500,
        label="Option A",
        widget=forms.TextInput(attrs={
            "class": "form-control"
        })
    )

    option_b = forms.CharField(
        max_length=500,
        label="Option B",
        widget=forms.TextInput(attrs={
            "class": "form-control"
        })
    )

    option_c = forms.CharField(
        max_length=500,
        label="Option C",
        widget=forms.TextInput(attrs={
            "class": "form-control"
        })
    )

    option_d = forms.CharField(
        max_length=500,
        label="Option D",
        widget=forms.TextInput(attrs={
            "class": "form-control"
        })
    )

    correct_option = forms.ChoiceField(
        choices=[
            ("A", "Option A"),
            ("B", "Option B"),
            ("C", "Option C"),
            ("D", "Option D"),
        ],
        widget=forms.Select(attrs={
            "class": "form-control"
        })
    )

    class Meta:
        model = AssessmentQuestion

        fields = [
            "question_text",
            "marks",
            "order",
        ]

        widgets = {
            "question_text": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Enter your question"
            }),

            "marks": forms.NumberInput(attrs={
                "class": "form-control",
                "min": 1
            }),

            "order": forms.NumberInput(attrs={
                "class": "form-control",
                "min": 1
            }),
        }

    def clean_marks(self):
        marks = self.cleaned_data["marks"]

        if marks < 1:
            raise forms.ValidationError(
                "Question marks must be at least 1."
            )

        return marks
