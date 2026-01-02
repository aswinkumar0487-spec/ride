from django.urls import path
from . import views

urlpatterns = [
    path('', views.notification_list, name='notifications'),
    path('read/<int:notification_id>/', views.mark_read, name='mark_notification_read'),
]
