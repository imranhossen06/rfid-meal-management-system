from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import datetime


class MealSchedule(models.Model):
    MEAL_TYPE_CHOICES = [
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner'),
    ]

    meal_type = models.CharField(max_length=20, choices=MEAL_TYPE_CHOICES, unique=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_active = models.BooleanField(default=True)
    description = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"{self.get_meal_type_display()}: {self.start_time} - {self.end_time}"

    class Meta:
        verbose_name = 'Meal Schedule'
        verbose_name_plural = 'Meal Schedules'

    @staticmethod
    def get_current_meal():
        now = timezone.localtime(timezone.now()).time()
        for schedule in MealSchedule.objects.filter(is_active=True):
            if schedule.start_time <= now <= schedule.end_time:
                return schedule
        return None


class MealAttendance(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='meal_attendances')
    meal_schedule = models.ForeignKey(MealSchedule, on_delete=models.CASCADE)
    date = models.DateField()
    scan_time = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='present')
    notes = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        unique_together = ['user', 'meal_schedule', 'date']
        verbose_name = 'Meal Attendance'
        verbose_name_plural = 'Meal Attendances'
        ordering = ['-date', '-scan_time']

    def __str__(self):
        return f"{self.user.username} - {self.meal_schedule.meal_type} - {self.date}"


class FoodPresenceToken(models.Model):
    STATUS_CHOICES = [
        ('confirmed', 'Will Eat'),
        ('absent', 'Will Not Eat'),
        ('pending', 'Pending'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='food_tokens')
    date = models.DateField()
    meal_schedule = models.ForeignKey(MealSchedule, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    submitted_at = models.DateTimeField(auto_now=True)
    reason = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        unique_together = ['user', 'meal_schedule', 'date']
        verbose_name = 'Food Presence Token'
        verbose_name_plural = 'Food Presence Tokens'
        ordering = ['-date']

    def __str__(self):
        return f"{self.user.username} - {self.meal_schedule.meal_type} - {self.date} - {self.status}"


class MealCategory(models.Model):
    CATEGORY_CHOICES = [
        ('vip', 'VIP Meal'),
        ('premium', 'Premium Meal'),
        ('casual', 'Casual Meal'),
    ]
    USER_TYPE_CHOICES = [
        ('permanent', 'Permanent'),
        ('guest', 'Guest'),
    ]

    name = models.CharField(max_length=50, choices=CATEGORY_CHOICES, unique=True)
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='permanent')
    description = models.TextField(blank=True, null=True)
    breakfast_price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    lunch_price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    dinner_price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.get_name_display()} ({self.get_user_type_display()})"

    class Meta:
        verbose_name = 'Meal Category'
        verbose_name_plural = 'Meal Categories'