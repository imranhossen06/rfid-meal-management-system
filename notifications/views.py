from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone

from .models import Notification


def is_admin(user):
    return user.is_staff or user.is_superuser


@login_required
def notification_list(request):
    notifications = Notification.objects.filter(recipient=request.user).order_by('-created_at')
    # Mark all as read when viewing
    unread = notifications.filter(is_read=False)
    unread.update(is_read=True, read_at=timezone.now())
    return render(request, 'notifications/list.html', {'notifications': notifications})


@login_required
def notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notif.is_read = True
    notif.read_at = timezone.now()
    notif.save()
    return redirect('notification_list')


@login_required
@user_passes_test(is_admin)
def send_notification(request):
    if request.method == 'POST':
        recipient_id = request.POST.get('recipient_id')
        send_to_all = request.POST.get('send_to_all') == 'on'
        title = request.POST.get('title', '').strip()
        message = request.POST.get('message', '').strip()
        notification_type = request.POST.get('notification_type', 'general')

        if not title or not message:
            messages.error(request, 'Title and message are required.')
        else:
            if send_to_all:
                recipients = User.objects.filter(is_active=True)
            else:
                recipients = User.objects.filter(pk=recipient_id)

            created = 0
            for recipient in recipients:
                Notification.objects.create(
                    recipient=recipient,
                    sender=request.user,
                    title=title,
                    message=message,
                    notification_type=notification_type,
                )
                created += 1
            messages.success(request, f'Notification sent to {created} user(s)!')
            return redirect('send_notification')

    users = User.objects.filter(is_active=True).order_by('username')
    return render(request, 'notifications/send.html', {
        'users': users,
        'type_choices': Notification.TYPE_CHOICES,
    })


@login_required
@user_passes_test(is_admin)
def notification_admin_list(request):
    notifications = Notification.objects.select_related('recipient', 'sender').order_by('-created_at')[:100]
    return render(request, 'notifications/admin_list.html', {'notifications': notifications})