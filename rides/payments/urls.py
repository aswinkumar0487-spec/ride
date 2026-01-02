from django.urls import path
from . import views

urlpatterns = [
    path('checkout/<str:type>/<int:id>/', views.checkout, name='checkout'),
    path('admin-transactions/', views.admin_transactions, name='admin_transactions'),
    path('earnings/', views.provider_earnings, name='provider_earnings'),
]
