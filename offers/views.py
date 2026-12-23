from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction

from jobs.models import JobApplication
from notifications.services import create_notification

from .models import Offer
from .forms import OfferForm


def is_recruiter(user):
    return (
        user.is_authenticated
        and (
            user.is_staff
            or user.groups.filter(name="Recruiter").exists()
        )
    )


@login_required
def recruiter_offers(request):

    if not is_recruiter(request.user):
        messages.error(request, "Recruiter access required.")
        return redirect("home")

    offers = Offer.objects.filter(
        recruiter=request.user
    ).select_related(
        "application__candidate",
        "application__job",
    )

    # Offer statistics
    total_offers = offers.count()
    pending_offers = offers.filter(status="Pending").count()
    accepted_offers = offers.filter(status="Accepted").count()
    rejected_offers = offers.filter(status="Rejected").count()

    context = {
        "offers": offers,
        "total_offers": total_offers,
        "pending_offers": pending_offers,
        "accepted_offers": accepted_offers,
        "rejected_offers": rejected_offers,
    }

    return render(
        request,
        "offers/recruiter_offers.html",
        context,
    )


@login_required
def create_offer(request, application_id):

    if not is_recruiter(request.user):
        messages.error(request, "Recruiter access required.")
        return redirect("home")

    application = get_object_or_404(
        JobApplication.objects.select_related(
            "candidate",
            "job",
        ),
        id=application_id,
    )

    if (
        not request.user.is_staff
        and application.job.recruiter_id != request.user.id
    ):
        messages.error(
            request,
            "You cannot create an offer for this application."
        )
        return redirect("jobs:recruiter_jobs")

    if Offer.objects.filter(application=application).exists():
        messages.warning(
            request,
            "An offer already exists for this application."
        )
        return redirect("offers:recruiter_list")

    if request.method == "POST":
        form = OfferForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                offer = form.save(commit=False)
                offer.application = application
                offer.recruiter = request.user
                offer.save()

                create_notification(
                    recipient=application.candidate,
                    title="New Job Offer Received",
                    message=(
                        f"You have received a job offer for "
                        f"{application.job.title} at "
                        f"{application.job.company_name}."
                    ),
                    notification_type="offer",
                    link=f"/offers/my-offers/{offer.id}/",
                )

            messages.success(
                request,
                "Job offer sent successfully."
            )

            return redirect("offers:recruiter_list")

    else:
        form = OfferForm()

    return render(
        request,
        "offers/create_offer.html",
        {
            "form": form,
            "application": application,
        },
    )


@login_required
def candidate_offers(request):

    offers = Offer.objects.filter(
        application__candidate=request.user
    ).select_related(
        "application__job",
        "recruiter",
    )

    today = timezone.localdate()

    for offer in offers:
        if (
            offer.status == "Pending"
            and offer.expiry_date < today
        ):
            offer.status = "Expired"
            offer.save(update_fields=["status", "updated_at"])

    return render(
        request,
        "offers/candidate_offers.html",
        {"offers": offers},
    )


@login_required
def offer_detail(request, offer_id):

    offer = get_object_or_404(
        Offer.objects.select_related(
            "application__candidate",
            "application__job",
            "recruiter",
        ),
        id=offer_id,
    )

    is_candidate = (
        offer.application.candidate_id == request.user.id
    )

    is_owner = offer.recruiter_id == request.user.id

    if not (
        is_candidate
        or is_owner
        or request.user.is_staff
    ):
        messages.error(
            request,
            "You are not authorized to view this offer."
        )
        return redirect("home")

    if (
        offer.status == "Pending"
        and offer.expiry_date < timezone.localdate()
    ):
        offer.status = "Expired"
        offer.save(update_fields=["status", "updated_at"])

    return render(
        request,
        "offers/offer_detail.html",
        {
            "offer": offer,
            "is_candidate": is_candidate,
        },
    )


@login_required
def respond_to_offer(request, offer_id, response):

    if request.method != "POST":
        messages.error(request, "Invalid request.")
        return redirect("offers:candidate_list")

    offer = get_object_or_404(
        Offer.objects.select_related(
            "application__candidate",
            "application__job",
        ),
        id=offer_id,
    )

    if offer.application.candidate_id != request.user.id:
        messages.error(
            request,
            "You cannot respond to this offer."
        )
        return redirect("offers:candidate_list")

    if offer.status != "Pending":
        messages.warning(
            request,
            "This offer is no longer available."
        )
        return redirect(
            "offers:detail",
            offer_id=offer.id
        )

    if offer.expiry_date < timezone.localdate():

        offer.status = "Expired"
        offer.save(update_fields=["status", "updated_at"])

        messages.error(request, "This offer has expired.")

        return redirect(
            "offers:detail",
            offer_id=offer.id
        )

    if response not in ["accept", "reject"]:
        messages.error(request, "Invalid offer response.")
        return redirect(
            "offers:detail",
            offer_id=offer.id
        )

    with transaction.atomic():

        offer.status = (
            "Accepted" if response == "accept" else "Rejected"
        )

        offer.responded_at = timezone.now()

        offer.save(
            update_fields=[
                "status",
                "responded_at",
                "updated_at",
            ]
        )

        if response == "accept":
            offer.application.status = "Selected"
            offer.application.save(update_fields=["status"])

        create_notification(
            recipient=offer.recruiter,
            title="Candidate Responded to Job Offer",
            message=(
                f"{request.user.username} has "
                f"{offer.status.lower()} the offer for "
                f"{offer.application.job.title}."
            ),
            notification_type="offer",
            link="/offers/recruiter/",
        )

    messages.success(
        request,
        f"Job offer {offer.status.lower()} successfully."
    )

    return redirect(
        "offers:detail",
        offer_id=offer.id
    )