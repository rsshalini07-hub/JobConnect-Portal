from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [

    path(
        "",
        views.admin_dashboard,
        name="admin_dashboard"
    ),

    path(
        "users/",
        views.admin_users,
        name="admin_users"
    ),

    path(
        "users/<int:user_id>/",
        views.admin_user_detail,
        name="admin_user_detail"
    ),

    path(
        "users/<int:user_id>/toggle/",
        views.toggle_user_status,
        name="toggle_user_status"
    ),

    path(
        "activity-logs/",
        views.admin_activity_logs,
        name="admin_activity_logs"
    ),


   path(
    "reports-analytics/",
    views.admin_reports_analytics,
    name="admin_reports_analytics"
   ),



]