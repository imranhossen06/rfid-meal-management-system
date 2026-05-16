from django.urls import path
from . import views

urlpatterns = [
    path('', views.notification_list, name='notification_list'),
    path('<int:pk>/read/', views.notification_read, name='notification_read'),
    path('send/', views.send_notification, name='send_notification'),
    path('admin/', views.notification_admin_list, name='notification_admin_list'),
]