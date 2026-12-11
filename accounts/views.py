from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .models import User
from .forms import ResidentRegistrationForm, StaffCreationForm, UserLoginForm, ProfileUpdateForm
from .decorators import admin_required

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
        
    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            login_id = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            # Allow login with either username or email
            user_obj = User.objects.filter(Q(username__iexact=login_id) | Q(email__iexact=login_id)).first()
            if user_obj:
                user = authenticate(request, username=user_obj.username, password=password)
            else:
                user = None

            if user is not None:
                if user.is_active:
                    login(request, user)
                    messages.success(request, f"Welcome back, {user.first_name or user.username}! Logged in as {user.get_role_display()}.")
                    return redirect('dashboard_redirect')
                else:
                    messages.error(request, "Your account has been deactivated. Please contact the administrator.")
            else:
                messages.error(request, "Invalid username/email or password.")
    else:
        form = UserLoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
        
    if request.method == 'POST':
        form = ResidentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Registration successful! You can now log in with your credentials.")
            return redirect('login')
        else:
            messages.error(request, "Please correct the errors in the registration form below.")
    else:
        form = ResidentRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been successfully logged out.")
    return redirect('login')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile details have been updated successfully.")
            return redirect('profile')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ProfileUpdateForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form})


@admin_required
def manage_staff_view(request):
    staff_members = User.objects.filter(role=User.ROLE_STAFF).order_by('-date_joined')
    
    if request.method == 'POST':
        form = StaffCreationForm(request.POST)
        if form.is_valid():
            staff = form.save()
            messages.success(request, f"Maintenance staff '{staff.get_full_name() or staff.username}' ({staff.specialization}) created successfully.")
            return redirect('manage_staff')
        else:
            messages.error(request, "Could not add staff member. Please check form errors.")
    else:
        form = StaffCreationForm()

    return render(request, 'accounts/manage_staff.html', {
        'staff_members': staff_members,
        'form': form
    })


@admin_required
def manage_residents_view(request):
    residents = User.objects.filter(role=User.ROLE_RESIDENT).order_by('-date_joined')
    search = request.GET.get('search', '').strip()
    if search:
        residents = residents.filter(
            Q(username__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(email__icontains=search) |
            Q(phone__icontains=search) |
            Q(address__icontains=search)
        )
    return render(request, 'accounts/manage_residents.html', {
        'residents': residents,
        'search': search,
        'total_count': residents.count()
    })


@admin_required
def toggle_user_status_view(request, user_id):
    target_user = get_object_or_404(User, id=user_id)
    if target_user == request.user:
        messages.error(request, "You cannot deactivate your own administrative account.")
        return redirect(request.META.get('HTTP_REFERER', 'dashboard_redirect'))

    target_user.is_active = not target_user.is_active
    target_user.save()
    status_str = "activated" if target_user.is_active else "deactivated"
    messages.success(request, f"Account for {target_user.username} has been {status_str}.")
    return redirect(request.META.get('HTTP_REFERER', 'dashboard_redirect'))
