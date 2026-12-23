from django.contrib import admin
from django.utils import timezone
from .models import CompanyVerification


@admin.register(CompanyVerification)
class CompanyVerificationAdmin(admin.ModelAdmin):

    list_display = (
        "company_name",
        "user",
        "registration_number",
        "company_email",
        "status",
        "submitted_at",
    )

    list_filter = ("status", "submitted_at")
    search_fields = (
        "company_name",
        "registration_number",
        "company_email",
        "user__username",
    )

    readonly_fields = (
        "submitted_at",
        "updated_at",
        "reviewed_at",
        "reviewed_by",
    )

    actions = ["approve_companies", "reject_companies"]

    @admin.action(description="Approve selected companies")
    def approve_companies(self, request, queryset):

        queryset.update(
            status="Approved",
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
            admin_remarks="Company verification approved."
        )

    @admin.action(description="Reject selected companies")
    def reject_companies(self, request, queryset):

        queryset.update(
            status="Rejected",
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
            admin_remarks="Company verification rejected. Please contact the administrator."
        )