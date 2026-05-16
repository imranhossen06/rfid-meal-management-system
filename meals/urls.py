from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('history/', views.meal_history, name='meal_history'),
    path('food-token/', views.food_token, name='food_token'),
    path('schedules/', views.meal_schedule_list, name='meal_schedule_list'),
    path('schedules/add/', views.meal_schedule_edit, name='meal_schedule_add'),
    path('schedules/<int:pk>/edit/', views.meal_schedule_edit, name='meal_schedule_edit'),
    path('categories/', views.meal_category_list, name='meal_category_list'),
    path('categories/add/', views.meal_category_edit, name='meal_category_add'),
    path('categories/<int:pk>/edit/', views.meal_category_edit, name='meal_category_edit'),
    path('attendance/', views.attendance_overview, name='attendance_overview'),
]