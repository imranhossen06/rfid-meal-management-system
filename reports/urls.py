from django.urls import path
from . import views

urlpatterns = [
    path('daily/', views.daily_report, name='daily_report'),
    path('monthly/', views.monthly_report, name='monthly_report'),
    path('rfid/', views.rfid_scan_report, name='rfid_scan_report'),
    path('attendance/', views.user_attendance_report, name='user_attendance_report'),
]