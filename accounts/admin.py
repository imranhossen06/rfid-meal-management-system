from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'user_type', 'meal_category', 'department', 'employee_id', 'is_active_meal']
    list_filter = ['user_type', 'meal_category', 'is_active_meal']
    search_fields = ['user__username', 'user__email', 'employee_id', 'department']
    list_editable = ['is_active_meal']