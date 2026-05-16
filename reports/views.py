from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Count, Q
import datetime

from meals.models import MealAttendance, FoodPresenceToken, MealSchedule
from rfid.models import RFIDScanLog
from accounts.models import UserProfile


def is_admin(user):
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_admin)
def daily_report(request):
    today = timezone.localdate()
    date_str = request.GET.get('date', str(today))
    try:
        selected_date = datetime.date.fromisoformat(date_str)
    except ValueError:
        selected_date = today

    schedules = MealSchedule.objects.all()
    report_data = []
    total_meals = 0

    for schedule in schedules:
        present = MealAttendance.objects.filter(
            date=selected_date, meal_schedule=schedule, status='present'
        ).select_related('user', 'user__profile')
        absent = FoodPresenceToken.objects.filter(
            date=selected_date, meal_schedule=schedule, status='absent'
        ).select_related('user')
        count = present.count()
        total_meals += count
        report_data.append({
            'schedule': schedule,
            'present_count': count,
            'absent_count': absent.count(),
            'present_users': present,
            'absent_users': absent,
        })

    return render(request, 'reports/daily_report.html', {
        'report_data': report_data,
        'selected_date': selected_date,
        'total_meals': total_meals,
    })


@login_required
@user_passes_test(is_admin)
def monthly_report(request):
    today = timezone.localdate()
    year = int(request.GET.get('year', today.year))
    month = int(request.GET.get('month', today.month))

    month_start = datetime.date(year, month, 1)
    if month == 12:
        month_end = datetime.date(year + 1, 1, 1) - datetime.timedelta(days=1)
    else:
        month_end = datetime.date(year, month + 1, 1) - datetime.timedelta(days=1)

    users = User.objects.filter(is_active=True).select_related('profile')
    user_stats = []
    for u in users:
        meals = MealAttendance.objects.filter(
            user=u, date__range=[month_start, month_end], status='present'
        )
        breakdown = {}
        for schedule in MealSchedule.objects.all():
            breakdown[schedule.meal_type] = meals.filter(meal_schedule=schedule).count()
        user_stats.append({
            'user': u,
            'total': meals.count(),
            'breakdown': breakdown,
        })

    user_stats.sort(key=lambda x: x['total'], reverse=True)

    # Daily totals for chart
    daily_totals = []
    current = month_start
    while current <= month_end:
        daily_totals.append({
            'date': str(current),
            'count': MealAttendance.objects.filter(date=current, status='present').count()
        })
        current += datetime.timedelta(days=1)

    return render(request, 'reports/monthly_report.html', {
        'user_stats': user_stats,
        'month_start': month_start,
        'month_end': month_end,
        'year': year,
        'month': month,
        'months': range(1, 13),
        'years': range(today.year - 2, today.year + 1),
        'daily_totals': daily_totals,
        'schedules': MealSchedule.objects.all(),
    })


@login_required
@user_passes_test(is_admin)
def rfid_scan_report(request):
    today = timezone.localdate()
    date_str = request.GET.get('date', str(today))
    try:
        selected_date = datetime.date.fromisoformat(date_str)
    except ValueError:
        selected_date = today

    logs = RFIDScanLog.objects.filter(
        scan_time__date=selected_date
    ).select_related('user', 'card').order_by('-scan_time')

    status_counts = {}
    for choice in RFIDScanLog.STATUS_CHOICES:
        status_counts[choice[0]] = logs.filter(status=choice[0]).count()

    return render(request, 'reports/rfid_report.html', {
        'logs': logs,
        'selected_date': selected_date,
        'status_counts': status_counts,
        'total': logs.count(),
    })


@login_required
@user_passes_test(is_admin)
def user_attendance_report(request):
    today = timezone.localdate()
    month_start = today.replace(day=1)

    users = User.objects.filter(is_active=True).select_related('profile')
    user_data = []
    for u in users:
        total = MealAttendance.objects.filter(
            user=u, date__gte=month_start, status='present'
        ).count()
        absent_tokens = FoodPresenceToken.objects.filter(
            user=u, date__gte=month_start, status='absent'
        ).count()
        user_data.append({
            'user': u,
            'total_meals': total,
            'absent_count': absent_tokens,
        })

    user_data.sort(key=lambda x: x['total_meals'], reverse=True)
    return render(request, 'reports/user_attendance.html', {
        'user_data': user_data,
        'month_start': month_start,
    })