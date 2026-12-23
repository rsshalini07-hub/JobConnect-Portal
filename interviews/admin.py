from django.contrib import admin
from .models import Interview, InterviewRescheduleRequest


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "application",
        "recruiter",
        "interview_round",
        "scheduled_at",
        "mode",
        "status",
        "result",
    )

    list_filter = (
        "interview_round",
        "mode",
        "status",
        "result",
    )

    search_fields = (
        "application__candidate__username",
        "application__job__title",
        "application__job__company_name",
    )


@admin.register(InterviewRescheduleRequest)
class InterviewRescheduleRequestAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "interview",
        "candidate",
        "requested_at",
        "status",
    )

    list_filter = ("status",)

    search_fields = (
        "candidate__username",
        "interview__application__job__title",
    )