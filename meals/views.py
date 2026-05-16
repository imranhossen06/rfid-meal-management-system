from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count
from django.http import JsonResponse
import datetime

from .models import MealSchedule, MealAttendance, FoodPresenceToken, MealCategory
from accounts.models import UserProfile
from notifications.models import Notification


def is_admin(user):
    return user.is_staff or user.is_superuser


@login_required
def dashboard(request):
    today = timezone.localdate()
    current_meal = MealSchedule.get_current_meal()
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    # Today's attendance
    today_attendance = MealAttendance.objects.filter(user=request.user, date=today)

    # Today's tokens
    today_tokens = FoodPresenceToken.objects.filter(user=request.user, date=today)

    # Unread notifications
    unread_notifications = Notification.objects.filter(
        recipient=request.user, is_read=False
    ).order_by('-created_at')[:5]

    # Stats for user
    month_start = today.replace(day=1)
    monthly_meals = MealAttendance.objects.filter(
        user=request.user, date__gte=month_start, status='present'
    ).count()

    # Admin stats
    admin_stats = {}
    if is_admin(request.user):
        admin_stats = {
            'total_users': User.objects.count(),
            'today_meals': MealAttendance.objects.filter(date=today, status='present').count(),
            'absent_today': FoodPresenceToken.objects.filter(date=today, status='absent').count(),
            'active_rfid': 0,
        }
        try:
            from rfid.models import RFIDCard
            admin_stats['active_rfid'] = RFIDCard.objects.filter(is_active=True).count()
        except Exception:
            pass

        # Recent scan logs
        try:
            from rfid.models import RFIDScanLog
            admin_stats['recent_scans'] = RFIDScanLog.objects.select_related('user').order_by('-scan_time')[:8]
        except Exception:
            admin_stats['recent_scans'] = []

        # Meal counts per type today
        meal_counts = {}
        for meal in MealSchedule.objects.all():
            meal_counts[meal.meal_type] = MealAttendance.objects.filter(
                date=today, meal_schedule=meal, status='present'
            ).count()
        admin_stats['meal_counts'] = meal_counts

    schedules = MealSchedule.objects.filter(is_active=True)

    return render(request, 'meals/dashboard.html', {
        'profile': profile,
        'current_meal': current_meal,
        'today_attendance': today_attendance,
        'today_tokens': today_tokens,
        'unread_notifications': unread_notifications,
        'monthly_meals': monthly_meals,
        'admin_stats': admin_stats,
        'schedules': schedules,
        'today': today,
        'now': timezone.localtime(timezone.now()),
    })


@login_required
def meal_history(request):
    meals = MealAttendance.objects.filter(user=request.user).order_by('-date', '-scan_time')
    return render(request, 'meals/meal_history.html', {'meals': meals})


@login_required
def food_token(request):
    today = timezone.localdate()
    schedules = MealSchedule.objects.filter(is_active=True)
    tokens = {t.meal_schedule_id: t for t in FoodPresenceToken.objects.filter(user=request.user, date=today)}

    if request.method == 'POST':
        meal_id = request.POST.get('meal_schedule_id')
        status = request.POST.get('status')
        reason = request.POST.get('reason', '')
        schedule = get_object_or_404(MealSchedule, pk=meal_id)
        token, created = FoodPresenceToken.objects.get_or_create(
            user=request.user, date=today, meal_schedule=schedule,
            defaults={'status': status, 'reason': reason}
        )
        if not created:
            token.status = status
            token.reason = reason
            token.save()

        if status == 'absent':
            # Create notification for admins
            for admin_user in User.objects.filter(is_staff=True):
                Notification.objects.create(
                    recipient=admin_user,
                    sender=request.user,
                    title='User Marked Absent',
                    message=f"{request.user.get_full_name() or request.user.username} marked absent for {schedule.get_meal_type_display()} on {today}.",
                    notification_type='absent_alert',
                )
        messages.success(request, f'Food token updated for {schedule.get_meal_type_display()}!')
        return redirect('food_token')

    return render(request, 'meals/food_token.html', {
        'schedules': schedules,
        'tokens': tokens,
        'today': today,
    })


@login_required
@user_passes_test(is_admin)
def meal_schedule_list(request):
    schedules = MealSchedule.objects.all()
    return render(request, 'meals/schedule_list.html', {'schedules': schedules})


@login_required
@user_passes_test(is_admin)
def meal_schedule_edit(request, pk=None):
    if pk:
        schedule = get_object_or_404(MealSchedule, pk=pk)
    else:
        schedule = None

    if request.method == 'POST':
        meal_type = request.POST.get('meal_type')
        start_time = request.POST.get('start_time')
        end_time = request.POST.get('end_time')
        is_active = request.POST.get('is_active') == 'on'
        description = request.POST.get('description', '')

        if schedule:
            schedule.meal_type = meal_type
            schedule.start_time = start_time
            schedule.end_time = end_time
            schedule.is_active = is_active
            schedule.description = description
            schedule.save()
            messages.success(request, 'Schedule updated!')
        else:
            MealSchedule.objects.create(
                meal_type=meal_type, start_time=start_time,
                end_time=end_time, is_active=is_active, description=description
            )
            messages.success(request, 'Schedule created!')
        return redirect('meal_schedule_list')

    return render(request, 'meals/schedule_form.html', {'schedule': schedule})


@login_required
@user_passes_test(is_admin)
def meal_category_list(request):
    categories = MealCategory.objects.all()
    return render(request, 'meals/category_list.html', {'categories': categories})


@login_required
@user_passes_test(is_admin)
def meal_category_edit(request, pk=None):
    if pk:
        category = get_object_or_404(MealCategory, pk=pk)
    else:
        category = None

    if request.method == 'POST':
        data = request.POST
        if category:
            category.name = data.get('name')
            category.user_type = data.get('user_type')
            category.description = data.get('description', '')
            category.breakfast_price = data.get('breakfast_price', 0)
            category.lunch_price = data.get('lunch_price', 0)
            category.dinner_price = data.get('dinner_price', 0)
            category.is_active = data.get('is_active') == 'on'
            category.save()
            messages.success(request, 'Category updated!')
        else:
            MealCategory.objects.create(
                name=data.get('name'),
                user_type=data.get('user_type'),
                description=data.get('description', ''),
                breakfast_price=data.get('breakfast_price', 0),
                lunch_price=data.get('lunch_price', 0),
                dinner_price=data.get('dinner_price', 0),
                is_active=data.get('is_active') == 'on',
            )
            messages.success(request, 'Category created!')
        return redirect('meal_category_list')

    return render(request, 'meals/category_form.html', {'category': category})


@login_required
@user_passes_test(is_admin)
def attendance_overview(request):
    today = timezone.localdate()
    date_str = request.GET.get('date', str(today))
    try:
        selected_date = datetime.date.fromisoformat(date_str)
    except ValueError:
        selected_date = today

    attendances = MealAttendance.objects.filter(date=selected_date).select_related(
        'user', 'user__profile', 'meal_schedule'
    ).order_by('meal_schedule__meal_type', 'user__username')

    absent_tokens = FoodPresenceToken.objects.filter(
        date=selected_date, status='absent'
    ).select_related('user', 'meal_schedule')

    meal_summary = {}
    for meal in MealSchedule.objects.all():
        meal_summary[meal.get_meal_type_display()] = {
            'present': MealAttendance.objects.filter(
                date=selected_date, meal_schedule=meal, status='present').count(),
            'absent': FoodPresenceToken.objects.filter(
                date=selected_date, meal_schedule=meal, status='absent').count(),
        }

    return render(request, 'meals/attendance_overview.html', {
        'attendances': attendances,
        'absent_tokens': absent_tokens,
        'selected_date': selected_date,
        'meal_summary': meal_summary,
    })