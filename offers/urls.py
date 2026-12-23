from django.urls import path
from . import views

app_name = "offers"

urlpatterns = [
    path(
        "recruiter/",
        views.recruiter_offers,
        name="recruiter_list",
    ),

    path(
        "create/<int:application_id>/",
        views.create_offer,
        name="create_offer",
    ),

    path(
        "my-offers/",
        views.candidate_offers,
        name="candidate_list",
    ),

    path(
        "my-offers/<int:offer_id>/",
        views.offer_detail,
        name="detail",
    ),

    path(
        "<int:offer_id>/respond/<str:response>/",
        views.respond_to_offer,
        name="respond",
    ),
]