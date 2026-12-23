from django.contrib import admin
from .models import Offer


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "get_candidate",
        "get_job",
        "offered_salary",
        "joining_date",
        "expiry_date",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "application__candidate__username",
        "application__candidate__email",
        "application__job__title",
        "application__job__company_name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "responded_at",
    )

    def get_candidate(self, obj):
        return obj.application.candidate.username

    get_candidate.short_description = "Candidate"

    def get_job(self, obj):
        return obj.application.job.title

    get_job.short_description = "Job"