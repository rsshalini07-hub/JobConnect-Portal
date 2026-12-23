
from django.contrib import admin

from .models import (
    Assessment,
    AssessmentQuestion,
    AssessmentOption,
    AssessmentAttempt,
    AssessmentAnswer,
)


class AssessmentOptionInline(admin.TabularInline):
    model = AssessmentOption
    extra = 4


class AssessmentQuestionInline(admin.TabularInline):
    model = AssessmentQuestion
    extra = 1


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "job",
        "recruiter",
        "duration_minutes",
        "total_marks",
        "is_active",
        "created_at",
    )

    list_filter = ("is_active", "created_at")

    search_fields = (
        "title",
        "job__title",
        "recruiter__username",
    )

    inlines = [AssessmentQuestionInline]


@admin.register(AssessmentQuestion)
class AssessmentQuestionAdmin(admin.ModelAdmin):

    list_display = (
        "question_text",
        "assessment",
        "marks",
        "order",
    )

    list_filter = ("assessment",)
    search_fields = ("question_text",)

    inlines = [AssessmentOptionInline]


@admin.register(AssessmentOption)
class AssessmentOptionAdmin(admin.ModelAdmin):

    list_display = (
        "option_text",
        "question",
        "is_correct",
    )

    list_filter = ("is_correct",)


@admin.register(AssessmentAttempt)
class AssessmentAttemptAdmin(admin.ModelAdmin):

    list_display = (
        "assessment",
        "application",
        "score",
        "total_marks",
        "status",
        "started_at",
        "submitted_at",
    )

    list_filter = ("status", "started_at")

    search_fields = (
        "assessment__title",
        "application__candidate__username",
    )


@admin.register(AssessmentAnswer)
class AssessmentAnswerAdmin(admin.ModelAdmin):

    list_display = (
        "attempt",
        "question",
        "selected_option",
        "is_correct",
        "marks_awarded",
    )

    list_filter = ("is_correct",)