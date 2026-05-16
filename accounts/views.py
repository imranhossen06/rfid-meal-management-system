from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from .forms import LoginForm, UserRegistrationForm, UserProfileForm, UserUpdateForm
from .models import UserProfile


def is_admin(user):
    return user.is_staff or user.is_superuser


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'accounts/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = UserProfileForm(instance=profile)
    return render(request, 'accounts/profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'profile': profile,
    })


@login_required
@user_passes_test(is_admin)
def user_list(request):
    users = User.objects.all().select_related('profile').order_by('-date_joined')
    return render(request, 'accounts/user_list.html', {'users': users})


# =========================================================================
# ফিক্সড: ক্র্যাশ বা IntegrityError ছাড়া ইউজার তৈরি করার জন্য সঠিক ফাংশন
# =========================================================================
@login_required
@user_passes_test(is_admin)
def user_create(request):
    if request.method == 'POST':
        user_form = UserRegistrationForm(request.POST)
        
        # প্রথমে সিগন্যালের ফাঁকা প্রোফাইলটি তৈরি হতে দেওয়ার জন্য ফর্মটিকে instance ছাড়া ইনিশিয়ালাইজ করা হলো
        profile_form = UserRegistrationForm(request.POST) 
        
        # আপনার কাস্টম প্রোফাইল ফর্ম
        profile_form = UserProfileForm(request.POST, request.FILES)

        if user_form.is_valid() and profile_form.is_valid():
            # ১. নতুন ইউজার সেভ করা (এটি সাথে সাথে ব্যাকএন্ড সিগন্যাল দিয়ে একটি ফাঁকা প্রোফাইল তৈরি করবে)
            user = user_form.save()
            
            # ২. সিগন্যাল দ্বারা তৈরি হওয়া প্রোফাইলটি ডাটাবেজ থেকে নিয়ে আসা
            profile, _ = UserProfile.objects.get_or_create(user=user)
            
            # ৩. ফর্মের ডাটাগুলো দিয়ে এক্সিস্টিং প্রোফাইল অবজেক্টটিকে আপডেট করা
            updated_profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
            if updated_profile_form.is_valid():
                updated_profile_form.save()

            messages.success(request, f'User {user.username} created successfully!')
            return redirect('user_list')
    else:
        user_form = UserRegistrationForm()
        profile_form = UserProfileForm()
        
    return render(request, 'accounts/user_form.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'title': 'Create New User',
    })
# =========================================================================


@login_required
@user_passes_test(is_admin)
def user_edit(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    profile, _ = UserProfile.objects.get_or_create(user=target_user)
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=target_user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'User updated successfully!')
            return redirect('user_list')
    else:
        user_form = UserUpdateForm(instance=target_user)
        profile_form = UserProfileForm(instance=profile)
    return render(request, 'accounts/user_form.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'title': 'Edit User',
        'target_user': target_user,
    })


@login_required
@user_passes_test(is_admin)
def user_delete(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        target_user.delete()
        messages.success(request, 'User deleted successfully!')
        return redirect('user_list')
    return render(request, 'accounts/user_confirm_delete.html', {'target_user': target_user})


@login_required
@user_passes_test(is_admin)
def user_detail(request, pk):
    target_user = get_object_or_404(User, pk=pk)
    profile, _ = UserProfile.objects.get_or_create(user=target_user)
    from rfid.models import RFIDCard
    from meals.models import MealAttendance
    rfid_cards = RFIDCard.objects.filter(user=target_user)
    recent_meals = MealAttendance.objects.filter(user=target_user).order_by('-date')[:10] # আপনার মডেল ফিল্ড অনুযায়ী '-date' বা '-scan_time' করা হয়েছে
    return render(request, 'accounts/user_detail.html', {
        'target_user': target_user,
        'profile': profile,
        'rfid_cards': rfid_cards,
        'recent_meals': recent_meals,
    })