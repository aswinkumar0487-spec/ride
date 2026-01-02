"""
URL configuration for rides project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.contrib.auth import views as auth_views

# UI view imports for simple HTML pages
from vehicles import views as vehicles_views
from drivers import views as drivers_views
from services import views as services_views
from ride_hailing import views as rides_views

from .views import register_view, profile_view, home_view, about_view

urlpatterns = [
    # Render the home page
    path('', home_view, name='home'),
    path('about/', about_view, name='about'),

    # Auth views
    path('login/', auth_views.LoginView.as_view(template_name='login.html', redirect_authenticated_user=True), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', register_view, name='register'),
    path('profile/', profile_view, name='profile'),
    path('admin/', admin.site.urls),
    path('', include('vehicles.urls')),
    path('', include('drivers.urls')),
    path('', include('services.urls')),
    path('', include('ride_hailing.urls')),
    path('payments/', include('payments.urls')),
    path('notifications/', include('notifications.urls')),
    path('reports/', include('reports.urls')),

    # Simple UI pages for each app
    path('ui/vehicles/', vehicles_views.index, name='vehicles_ui'),
    path('ui/drivers/', drivers_views.index, name='drivers_ui'),
    path('ui/services/', services_views.index, name='services_ui'),
    path('ui/rides/', rides_views.index, name='rides_ui'),
    path('my-journeys/', rides_views.history, name='ride_history'),
    path('ui/services/action/<int:service_id>/', services_views.simulate_service_action, name='simulate_service_action'),
    path('ui/services/feedback/<int:service_id>/', services_views.submit_service_feedback, name='submit_service_feedback'),
    path('services/history/', services_views.service_history, name='service_history'),
]
