from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib.auth.forms import AuthenticationForm
from django.urls import reverse

from .forms import (
    RegistrationForm,
    UserUpdateForm,
    UserProfileUpdateForm
)

from .models import UserProfile


def register_view(request):

    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)

            messages.success(
                request,
                "Your JobConnect account has been created successfully!"
            )

            return redirect('home')

        messages.error(
            request,
            "Please correct the errors below."
        )

    else:
        form = RegistrationForm()

    return render(
        request,
        'accounts/register.html',
        {'form': form}
    )


class CustomLoginView(LoginView):

    template_name = 'accounts/login.html'
    authentication_form = AuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):

        # Respect the next URL if one was requested
        redirect_to = self.get_redirect_url()

        if redirect_to:
            return redirect_to

        # Get the logged-in user's profile
        profile, created = UserProfile.objects.get_or_create(
            user=self.request.user,
            defaults={'role': 'candidate'}
        )

        # Recruiter Dashboard
        if profile.role == 'recruiter':
            return reverse('recruiters:dashboard')

        # Admin Dashboard
        if profile.role == 'admin':
            return reverse('admin:index')

        # Candidate Dashboard
        return reverse('candidates:dashboard')


@login_required
def profile_view(request):

    profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={'role': 'candidate'}
    )

    if request.method == 'POST':

        user_form = UserUpdateForm(
            request.POST,
            instance=request.user
        )

        profile_form = UserProfileUpdateForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if user_form.is_valid() and profile_form.is_valid():

            user_form.save()
            profile_form.save()

            messages.success(
                request,
                "Your profile has been updated successfully!"
            )

            return redirect('accounts:profile')

        messages.error(
            request,
            "Please correct the errors below."
        )

    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = UserProfileUpdateForm(instance=profile)

    return render(
        request,
        'accounts/profile.html',
        {
            'user_form': user_form,
            'profile_form': profile_form,
            'profile': profile,
        }
    )


@login_required
def logout_view(request):

    if request.method == 'POST':
        logout(request)

        messages.success(
            request,
            "You have logged out successfully."
        )

        return redirect('home')

    return redirect('home')