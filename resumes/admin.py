from django.contrib import admin
from .models import Resume


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):

    list_display = ("user", "resume_file", "uploaded_at", "updated_at")

    search_fields = ("user__username", "user__email")

    list_filter = ("uploaded_at",)