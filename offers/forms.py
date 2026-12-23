from django import forms
from django.utils import timezone
from .models import Offer


class OfferForm(forms.ModelForm):

    class Meta:
        model = Offer

        fields = [
            "offered_salary",
            "joining_date",
            "expiry_date",
            "offer_message",
        ]

        widgets = {
            "offered_salary": forms.NumberInput(attrs={
                "class": "form-control",
                "placeholder": "Enter offered salary",
                "min": "1",
                "step": "0.01",
            }),

            "joining_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),

            "expiry_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),

            "offer_message": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Enter offer details or additional message",
            }),
        }

    def clean_offered_salary(self):
        salary = self.cleaned_data["offered_salary"]

        if salary <= 0:
            raise forms.ValidationError(
                "Offered salary must be greater than zero."
            )

        return salary

    def clean(self):
        cleaned_data = super().clean()

        joining_date = cleaned_data.get("joining_date")
        expiry_date = cleaned_data.get("expiry_date")

        today = timezone.localdate()

        if joining_date and joining_date < today:
            self.add_error(
                "joining_date",
                "Joining date cannot be in the past."
            )

        if expiry_date and expiry_date < today:
            self.add_error(
                "expiry_date",
                "Expiry date cannot be in the past."
            )

        if joining_date and expiry_date:
            if expiry_date >= joining_date:
                self.add_error(
                    "expiry_date",
                    "Offer expiry date must be before the joining date."
                )

        return cleaned_data