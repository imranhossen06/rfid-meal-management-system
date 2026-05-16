from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
import json

from .models import RFIDCard, RFIDScanLog
from meals.models import MealSchedule, MealAttendance, FoodPresenceToken
from accounts.models import UserProfile


def is_admin(user):
    return user.is_staff or user.is_superuser


@login_required
@user_passes_test(is_admin)
def rfid_card_list(request):
    cards = RFIDCard.objects.select_related('user', 'user__profile').order_by('-issued_date')
    return render(request, 'rfid/card_list.html', {'cards': cards})


@login_required
@user_passes_test(is_admin)
def rfid_card_create(request):
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        card_uid = request.POST.get('card_uid', '').strip().upper()
        expiry_date = request.POST.get('expiry_date') or None
        notes = request.POST.get('notes', '')

        if not card_uid:
            card_uid = RFIDCard.generate_uid()

        user = get_object_or_404(User, pk=user_id)
        if RFIDCard.objects.filter(card_uid=card_uid).exists():
            messages.error(request, 'Card UID already exists!')
        else:
            RFIDCard.objects.create(
                user=user, card_uid=card_uid,
                expiry_date=expiry_date, notes=notes
            )
            messages.success(request, f'RFID Card assigned to {user.username}!')
        return redirect('rfid_card_list')

    users = User.objects.all().order_by('username')
    return render(request, 'rfid/card_form.html', {
        'users': users,
        'generated_uid': RFIDCard.generate_uid(),
    })


@login_required
@user_passes_test(is_admin)
def rfid_card_edit(request, pk):
    card = get_object_or_404(RFIDCard, pk=pk)
    if request.method == 'POST':
        card.card_uid = request.POST.get('card_uid', card.card_uid).strip().upper()
        card.is_active = request.POST.get('is_active') == 'on'
        card.expiry_date = request.POST.get('expiry_date') or None
        card.notes = request.POST.get('notes', '')
        card.save()
        messages.success(request, 'RFID Card updated!')
        return redirect('rfid_card_list')
    return render(request, 'rfid/card_edit.html', {'card': card})


@login_required
@user_passes_test(is_admin)
def rfid_card_delete(request, pk):
    card = get_object_or_404(RFIDCard, pk=pk)
    if request.method == 'POST':
        card.delete()
        messages.success(request, 'RFID Card deleted!')
        return redirect('rfid_card_list')
    return render(request, 'rfid/card_confirm_delete.html', {'card': card})


@login_required
def rfid_scan_terminal(request):
    """The main RFID scan simulation terminal."""
    return render(request, 'rfid/scan_terminal.html')


@login_required
def process_scan(request):
    """Process an RFID scan safely without any time restriction."""
    if request.method == 'POST':
        card_uid = request.POST.get('card_uid', '').strip().upper()
        ip_address = request.META.get('REMOTE_ADDR')

        if not card_uid:
            return JsonResponse({'status': 'failed', 'message': 'No card UID provided.'})

        now = timezone.localtime(timezone.now())
        today = now.date()

        # ১. ডাটাবেজে কার্ডটি আছে কি না খুঁজে দেখা
        try:
            card = RFIDCard.objects.select_related('user', 'user__profile').get(card_uid=card_uid)
        except RFIDCard.DoesNotExist:
            RFIDScanLog.objects.create(
                card_uid_scanned=card_uid, status='failed',
                message='Card not found in system.', ip_address=ip_address
            )
            return JsonResponse({'status': 'failed', 'message': 'Card not found in system.', 'icon': 'error'})

        # ২. কার্ড ইন-অ্যাক্টিভ বা গ্রুপ ব্লকড কি না চেক করা
        if not card.is_active:
            RFIDScanLog.objects.create(
                card=card, card_uid_scanned=card_uid, user=card.user,
                status='inactive', message='Card is inactive.', ip_address=ip_address
            )
            return JsonResponse({'status': 'failed', 'message': 'Card is inactive. Contact admin.', 'icon': 'error'})

        user = card.user
        profile = getattr(user, 'profile', None)

        # ৩. ইউজারের নিজস্ব মিল স্ট্যাটাস অ্যাক্টিভ কি না চেক করা
        if profile and not profile.is_active_meal:
            RFIDScanLog.objects.create(
                card=card, card_uid_scanned=card_uid, user=user,
                status='inactive', message='User meal access disabled.', ip_address=ip_address
            )
            return JsonResponse({'status': 'failed', 'message': 'Your meal access is disabled.', 'icon': 'error'})

        # ৪. সময় অনুযায়ী অটোমেটিক মিলের নাম নির্ধারণ (টাইম রেস্ট্রিকশন ছাড়া)
        current_hour = now.hour
        if 7 <= current_hour < 12:
            display_meal = 'Breakfast'
            meal_db_type = 'breakfast'
        elif 12 <= current_hour < 16:
            display_meal = 'Lunch'
            meal_db_type = 'lunch'
        else:
            display_meal = 'Dinner'
            meal_db_type = 'dinner'

        # ৫. ডাটাবেজ ক্র্যাশ (Server Error) ফিক্সিং লজিক
        # ডাটাবেজে আগে থেকে তৈরি করা যেকোনো একটি মিল শিডিউল অবজেক্ট ব্যাকআপ হিসেবে নেওয়া হচ্ছে
        current_meal_schedule = MealSchedule.objects.filter(meal_type=meal_db_type).first()
        if not current_meal_schedule:
            current_meal_schedule = MealSchedule.objects.first()

        # সেভ অ্যাটেনডেন্স (যদি ডাটাবেজে ন্যূনতম ১টি শিডিউলও তৈরি করা থাকে)
        if current_meal_schedule:
            MealAttendance.objects.create(
                user=user, 
                meal_schedule=current_meal_schedule, 
                date=today, 
                status='present'
            )

        # ৬. RFID এর ইতিহাস ট্র্যাকিংয়ের জন্য সাকসেস লগ তৈরি
        RFIDScanLog.objects.create(
            card=card, card_uid_scanned=card_uid, user=user,
            meal_type=meal_db_type, status='success',
            message=f'{display_meal} recorded successfully (Time Barrier Removed).', ip_address=ip_address
        )

        meal_cat = profile.get_meal_category_display() if profile else 'N/A'
        user_type = profile.get_user_type_display() if profile else 'N/A'

        return JsonResponse({
            'status': 'success',
            'message': f'Welcome! Enjoy your {display_meal}!',
            'icon': 'success',
            'user_name': user.get_full_name() or user.username,
            'meal_type': display_meal,
            'meal_category': meal_cat,
            'user_type': user_type,
            'time': now.strftime('%H:%M:%S'),
        })

    return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})


@login_required
@user_passes_test(is_admin)
def scan_logs(request):
    logs = RFIDScanLog.objects.select_related('user', 'card').order_by('-scan_time')[:200]
    return render(request, 'rfid/scan_logs.html', {'logs': logs})