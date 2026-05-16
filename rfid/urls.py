from django.urls import path
from . import views

urlpatterns = [
    path('cards/', views.rfid_card_list, name='rfid_card_list'),
    path('cards/create/', views.rfid_card_create, name='rfid_card_create'),
    path('cards/<int:pk>/edit/', views.rfid_card_edit, name='rfid_card_edit'),
    path('cards/<int:pk>/delete/', views.rfid_card_delete, name='rfid_card_delete'),
    path('terminal/', views.rfid_scan_terminal, name='rfid_terminal'),
    path('scan/', views.process_scan, name='process_scan'),
    path('logs/', views.scan_logs, name='scan_logs'),
    
    
    path('terminal/', views.rfid_scan_terminal, name='rfid_scan_terminal'),
    path('process-scan/', views.process_scan, name='process_scan'),
]