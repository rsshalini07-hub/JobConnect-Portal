from django import forms
from .models import CompanyVerification


class CompanyVerificationForm(forms.ModelForm):

    class Meta:
        model = CompanyVerification

        fields = [
            "company_name",
            "registration_number",
            "company_email",
            "company_phone",
            "website",
            "address",
            "company_document",
        ]

        widgets = {
            "company_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter registered company name"
            }),
            "registration_number": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Company registration number"
            }),
            "company_email": forms.EmailInput(attrs={
                "class": "form-control",
                "placeholder": "company@example.com"
            }),
            "company_phone": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Company contact number"
            }),
            "website": forms.URLInput(attrs={
                "class": "form-control",
                "placeholder": "https://www.example.com"
            }),
            "address": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Enter company address"
            }),
            "company_document": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".pdf,.jpg,.jpeg,.png"
            }),
        }

    def clean_company_phone(self):
        phone = self.cleaned_data["company_phone"].strip()

        if not phone.isdigit() or len(phone) != 10:
            raise forms.ValidationError(
                "Enter a valid 10-digit company phone number."
            )

        return phone

    def clean_company_document(self):
        document = self.cleaned_data.get("company_document")

        if document:
            allowed_extensions = [".pdf", ".jpg", ".jpeg", ".png"]
            extension = "." + document.name.rsplit(".", 1)[-1].lower()

            if extension not in allowed_extensions:
                raise forms.ValidationError(
                    "Only PDF, JPG, JPEG and PNG files are allowed."
                )

            if document.size > 5 * 1024 * 1024:
                raise forms.ValidationError(
                    "Document size must not exceed 5 MB."
                )

        return document