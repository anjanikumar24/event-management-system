from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from .forms import CustomAuthenticationForm, EventForm, SignUpForm
from .models import CustomUser, Event, Registration


def role_redirect(user):
    if user.role == CustomUser.Role.ORGANIZER:
        return 'organizer_dashboard'
    return 'participant_dashboard'


def signup_view(request):
    if request.user.is_authenticated:
        return redirect(role_redirect(request.user))

    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully.')
            return redirect(role_redirect(user))
    else:
        form = SignUpForm()
    return render(request, 'signup.html', {'form': form})


class RoleLoginView(LoginView):
    template_name = 'login.html'
    authentication_form = CustomAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy(role_redirect(self.request.user))


@login_required
def dashboard_redirect(request):
    return redirect(role_redirect(request.user))


def organizer_required(view_func):
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_organizer():
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapper


def participant_required(view_func):
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_participant():
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapper


@organizer_required
def organizer_dashboard(request):
    events = Event.objects.filter(created_by=request.user).annotate(registration_total=Count('registrations'))
    context = {
        'total_events': events.count(),
        'pending_events': events.filter(status=Event.Status.PENDING).count(),
        'approved_events': events.filter(status=Event.Status.APPROVED).count(),
        'registrations_received': Registration.objects.filter(event__created_by=request.user).count(),
        'recent_events': events[:5],
    }
    return render(request, 'organizer_dashboard.html', context)


@organizer_required
def create_event(request):
    if request.method == 'POST':
        form = EventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            messages.success(request, 'Event submitted for admin approval.')
            return redirect('organizer_dashboard')
    else:
        form = EventForm()
    return render(request, 'create_event.html', {'form': form})


@organizer_required
def edit_event(request, pk):
    event = get_object_or_404(Event, pk=pk, created_by=request.user)
    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, 'Event updated successfully.')
            return redirect('organizer_dashboard')
    else:
        form = EventForm(instance=event)
    return render(request, 'edit_event.html', {'form': form, 'event': event})


@organizer_required
def delete_event(request, pk):
    event = get_object_or_404(Event, pk=pk, created_by=request.user)
    if request.method == 'POST':
        event.delete()
        messages.success(request, 'Event deleted successfully.')
        return redirect('organizer_dashboard')
    return render(request, 'delete_event.html', {'event': event})


@organizer_required
def registrations_received(request):
    registrations = Registration.objects.filter(event__created_by=request.user).select_related('user', 'event')
    return render(request, 'registrations_received.html', {'registrations': registrations})


@participant_required
def participant_dashboard(request):
    events = Event.objects.filter(status=Event.Status.APPROVED).annotate(registration_total=Count('registrations'))
    title = request.GET.get('title', '').strip()
    date = request.GET.get('date', '').strip()
    location = request.GET.get('location', '').strip()

    if title:
        events = events.filter(title__icontains=title)
    if date:
        events = events.filter(date=date)
    if location:
        events = events.filter(location__icontains=location)

    registered_event_ids = set(
        Registration.objects.filter(user=request.user).values_list('event_id', flat=True)
    )
    context = {
        'events': events,
        'registered_event_ids': registered_event_ids,
        'filters': {'title': title, 'date': date, 'location': location},
        'registration_count': Registration.objects.filter(user=request.user).count(),
    }
    return render(request, 'participant_dashboard.html', context)


@login_required
def event_detail(request, pk):
    event = get_object_or_404(Event.objects.select_related('created_by'), pk=pk)
    if request.user.is_participant() and event.status != Event.Status.APPROVED:
        raise PermissionDenied
    if request.user.is_organizer() and event.created_by != request.user:
        raise PermissionDenied
    registration = None
    if request.user.is_participant():
        registration = Registration.objects.filter(user=request.user, event=event).first()
    return render(request, 'event_detail.html', {'event': event, 'registration': registration})


@participant_required
def register_event(request, pk):
    event = get_object_or_404(Event, pk=pk, status=Event.Status.APPROVED)
    if request.method != 'POST':
        return redirect('event_detail', pk=event.pk)
    if event.is_full:
        messages.error(request, 'This event is full.')
        return redirect('event_detail', pk=event.pk)
    try:
        Registration.objects.create(user=request.user, event=event)
        messages.success(request, 'You are registered for this event.')
    except IntegrityError:
        messages.info(request, 'You are already registered for this event.')
    return redirect('my_registrations')


@participant_required
def my_registrations(request):
    registrations = Registration.objects.filter(user=request.user).select_related('event')
    return render(request, 'my_registrations.html', {'registrations': registrations})


@participant_required
def cancel_registration(request, pk):
    registration = get_object_or_404(Registration, pk=pk, user=request.user)
    if request.method == 'POST':
        registration.delete()
        messages.success(request, 'Registration cancelled successfully.')
    return redirect('my_registrations')
