from django.contrib import admin
from .models import Job, SavedJob, JobApplication


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "company_name",
        "location",
        "job_type",
        "experience",
        "recruiter",
        "is_active",
        "created_at",
    )

    list_filter = (
        "job_type",
        "experience",
        "category",
        "is_active",
    )

    search_fields = (
        "title",
        "company_name",
        "location",
        "skills_required",
    )

    readonly_fields = ("created_at", "updated_at")


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):

    list_display = ("candidate", "job", "saved_at")
    search_fields = ("candidate__username", "job__title")
    readonly_fields = ("saved_at",)


@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):

    list_display = (
        "candidate",
        "job",
        "status",
        "applied_at",
    )

    list_filter = ("status", "applied_at")
    search_fields = (
        "candidate__username",
        "job__title",
        "job__company_name",
    )

    list_editable = ("status",)
    readonly_fields = ("applied_at", "updated_at")