from django.contrib import admin
from .models import MealSchedule, MealAttendance, FoodPresenceToken, MealCategory


@admin.register(MealSchedule)
class MealScheduleAdmin(admin.ModelAdmin):
    list_display = ['meal_type', 'start_time', 'end_time', 'is_active']
    list_editable = ['is_active']


@admin.register(MealAttendance)
class MealAttendanceAdmin(admin.ModelAdmin):
    list_display = ['user', 'meal_schedule', 'date', 'status', 'scan_time']
    list_filter = ['meal_schedule', 'status', 'date']
    search_fields = ['user__username', 'user__email']
    date_hierarchy = 'date'


@admin.register(FoodPresenceToken)
class FoodPresenceTokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'meal_schedule', 'date', 'status', 'submitted_at']
    list_filter = ['status', 'meal_schedule', 'date']
    search_fields = ['user__username']


@admin.register(MealCategory)
class MealCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'user_type', 'breakfast_price', 'lunch_price', 'dinner_price', 'is_active']
    list_editable = ['is_active']