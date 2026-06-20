from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        PARTICIPANT = 'participant', 'Participant'
        ORGANIZER = 'organizer', 'Organizer'

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices)

    def is_participant(self):
        return self.role == self.Role.PARTICIPANT

    def is_organizer(self):
        return self.role == self.Role.ORGANIZER


class Event(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'

    title = models.CharField(max_length=200)
    description = models.TextField()
    date = models.DateField()
    time = models.TimeField()
    location = models.CharField(max_length=255)
    capacity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='events',
        limit_choices_to={'role': CustomUser.Role.ORGANIZER},
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['date', 'time']

    def __str__(self):
        return self.title

    @property
    def registrations_count(self):
        return self.registrations.count()

    @property
    def seats_left(self):
        return max(self.capacity - self.registrations_count, 0)

    @property
    def is_full(self):
        return self.registrations_count >= self.capacity


class Registration(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='registrations',
        limit_choices_to={'role': CustomUser.Role.PARTICIPANT},
    )
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    registered_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-registered_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'event'], name='unique_user_event_registration'),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.event.title}'

    def clean(self):
        if self.user_id and not self.user.is_participant():
            raise ValidationError('Only participants can register for events.')
        if self.event_id and self.event.status != Event.Status.APPROVED:
            raise ValidationError('Only approved events can be registered for.')
        if self.event_id and self.event.is_full:
            raise ValidationError('This event has reached capacity.')
