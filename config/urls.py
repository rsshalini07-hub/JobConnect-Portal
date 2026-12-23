from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from config import views

urlpatterns = [
    path('admin/', admin.site.urls),

    path('', views.home, name='home'),

    path('accounts/', include('accounts.urls')),
    path('candidate/', include('candidates.urls')),
    path('resume/', include('resumes.urls')),
    path('jobs/', include('jobs.urls')),
    path('notifications/', include('notifications.urls')),
    path('interviews/', include('interviews.urls')),
    path('analytics/', include('analytics.urls')),
    path('assessments/', include('assessments.urls')),
    path('offers/', include('offers.urls')),
    path('chatbot/', include('chatbot.urls')),
    path('recruiter/', include('recruiters.urls')),

    # Custom Admin Dashboard
    path('admin-dashboard/', include('dashboard.urls')),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )