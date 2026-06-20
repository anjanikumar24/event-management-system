from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard_redirect, name='dashboard'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.RoleLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('organizer/dashboard/', views.organizer_dashboard, name='organizer_dashboard'),
    path('organizer/events/create/', views.create_event, name='create_event'),
    path('organizer/events/<int:pk>/edit/', views.edit_event, name='edit_event'),
    path('organizer/events/<int:pk>/delete/', views.delete_event, name='delete_event'),
    path('organizer/registrations/', views.registrations_received, name='registrations_received'),
    path('participant/dashboard/', views.participant_dashboard, name='participant_dashboard'),
    path('events/<int:pk>/', views.event_detail, name='event_detail'),
    path('events/<int:pk>/register/', views.register_event, name='register_event'),
    path('registrations/', views.my_registrations, name='my_registrations'),
    path('registrations/<int:pk>/cancel/', views.cancel_registration, name='cancel_registration'),
]
