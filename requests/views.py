from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q, Avg, Count
from django.core.paginator import Paginator
from .models import (
    ServiceRequest, ServiceCategory, RequestStatusHistory, PriorityHistory,
    RequestFeedback, SMSNotification
)
from .forms import (
    ServiceRequestForm, AdminReviewForm, StaffUpdateForm, ServiceCategoryForm,
    FeedbackForm
)
from .helpers import generate_request_id, get_staff_recommendations
from notifications.services import send_completion_sms
from accounts.decorators import resident_required, staff_required, admin_required
from accounts.models import User

@resident_required
def submit_request_view(request):
    if request.method == 'POST':
        form = ServiceRequestForm(request.POST, request.FILES)
        if form.is_valid():
            service_req = form.save(commit=False)
            service_req.resident = request.user
            service_req.request_id = generate_request_id()
            service_req.admin_priority = service_req.reported_priority
            service_req.status = ServiceRequest.STATUS_SUBMITTED
            service_req.save()

            # Record initial status in history
            RequestStatusHistory.objects.create(
                request=service_req,
                previous_status='None',
                new_status=ServiceRequest.STATUS_SUBMITTED,
                changed_by=request.user,
                remarks="Request submitted by resident."
            )

            # Record initial priority in history
            PriorityHistory.objects.create(
                request=service_req,
                previous_priority='None',
                new_priority=service_req.reported_priority,
                changed_by=request.user,
                reason="Initial priority reported by resident."
            )

            messages.success(
                request,
                f"Request submitted successfully! Request ID: {service_req.request_id} | Priority: {service_req.get_reported_priority_display()} | Status: Submitted"
            )
            return redirect('request_detail', request_id=service_req.request_id)
        else:
            messages.error(request, "Failed to submit request. Please verify the form errors.")
    else:
        form = ServiceRequestForm()

    return render(request, 'requests/submit_request.html', {'form': form})


@login_required
def request_list_view(request):
    user = request.user
    
    # Base queryset scoped by role
    if user.is_resident:
        qs = ServiceRequest.objects.filter(resident=user)
    elif user.is_staff_member:
        qs = ServiceRequest.objects.filter(assigned_staff=user)
    else:
        qs = ServiceRequest.objects.all()

    # Search query
    search = request.GET.get('search', '').strip()
    if search:
        qs = qs.filter(
            Q(request_id__icontains=search) |
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(resident__first_name__icontains=search) |
            Q(resident__last_name__icontains=search) |
            Q(resident__username__icontains=search)
        )

    # Filters
    status_filter = request.GET.get('status', '').strip()
    if status_filter:
        qs = qs.filter(status=status_filter)

    priority_filter = request.GET.get('priority', '').strip()
    if priority_filter:
        qs = qs.filter(admin_priority=priority_filter)

    category_filter = request.GET.get('category', '').strip()
    if category_filter:
        qs = qs.filter(category_id=category_filter)

    staff_filter = request.GET.get('staff', '').strip()
    if staff_filter and user.is_admin_user:
        if staff_filter == 'unassigned':
            qs = qs.filter(assigned_staff__isnull=True)
        else:
            qs = qs.filter(assigned_staff_id=staff_filter)

    # Sorting
    sort_by = request.GET.get('sort', 'priority')
    if sort_by == 'newest':
        qs = qs.order_by('-created_at')
    elif sort_by == 'oldest':
        qs = qs.order_by('created_at')
    else:
        # Default priority order: Urgent -> High -> Medium -> Low, oldest first
        qs = qs.priority_ordered()

    # Pagination
    paginator = Paginator(qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = ServiceCategory.objects.filter(active=True)
    staff_members = User.objects.filter(role=User.ROLE_STAFF, is_active=True) if user.is_admin_user else []

    return render(request, 'requests/request_list.html', {
        'page_obj': page_obj,
        'categories': categories,
        'staff_members': staff_members,
        'search': search,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'category_filter': category_filter,
        'staff_filter': staff_filter,
        'sort_by': sort_by,
        'total_count': qs.count(),
    })


@login_required
def request_detail_view(request, request_id):
    service_req = get_object_or_404(ServiceRequest, request_id=request_id)
    user = request.user

    # Role-based privacy protection
    if user.is_resident and service_req.resident != user:
        messages.error(request, "You are not authorized to view requests submitted by other residents.")
        return redirect('request_list')
    
    if user.is_staff_member and service_req.assigned_staff != user and not user.is_admin_user:
        messages.error(request, "You are not authorized to view this request as it is not assigned to you.")
        return redirect('request_list')

    # Staff quick update form handling
    staff_form = None
    if user.is_staff_member and service_req.assigned_staff == user:
        if request.method == 'POST' and 'staff_update_submit' in request.POST:
            staff_form = StaffUpdateForm(request.POST, instance=service_req)
            if staff_form.is_valid():
                old_status = service_req.status
                updated_req = staff_form.save(commit=False)
                new_status = updated_req.status

                if new_status == ServiceRequest.STATUS_COMPLETED and not updated_req.completed_at:
                    updated_req.completed_at = timezone.now()
                updated_req.save()

                # Trigger SMS notification to staff member on completion (Section 33)
                if new_status == ServiceRequest.STATUS_COMPLETED:
                    send_completion_sms(updated_req, user)

                # Record status history
                if old_status != new_status or updated_req.staff_remarks:
                    RequestStatusHistory.objects.create(
                        request=updated_req,
                        previous_status=old_status,
                        new_status=new_status,
                        changed_by=user,
                        remarks=f"Staff Remark: {updated_req.staff_remarks}"
                    )

                messages.success(request, f"Work progress updated to '{updated_req.get_status_display()}'.")
                return redirect('request_detail', request_id=service_req.request_id)
        else:
            staff_form = StaffUpdateForm(instance=service_req)

    status_history = service_req.status_history.all().order_by('timestamp')
    priority_history = service_req.priority_history.all().order_by('timestamp')

    # Feedback state
    has_feedback = hasattr(service_req, 'feedback')
    feedback = service_req.feedback if has_feedback else None
    feedback_form = None
    if user == service_req.resident and service_req.status in [ServiceRequest.STATUS_COMPLETED, ServiceRequest.STATUS_CLOSED] and not has_feedback:
        feedback_form = FeedbackForm()

    # SMS Notifications (Visible to Admin or assigned staff)
    sms_notifications = []
    if user.is_admin_user or (user.is_staff_member and service_req.assigned_staff == user):
        sms_notifications = service_req.sms_notifications.all().order_by('-created_at')

    # Status sequence helper for progress timeline
    all_statuses = [
        ('SUBMITTED', 'Submitted'),
        ('UNDER_REVIEW', 'Under Review'),
        ('ASSIGNED', 'Assigned'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('CLOSED', 'Closed')
    ]
    status_order = [s[0] for s in all_statuses]
    current_index = status_order.index(service_req.status) if service_req.status in status_order else 0

    return render(request, 'requests/request_detail.html', {
        'service_req': service_req,
        'status_history': status_history,
        'priority_history': priority_history,
        'staff_form': staff_form,
        'all_statuses': all_statuses,
        'current_status_index': current_index,
        'has_feedback': has_feedback,
        'feedback': feedback,
        'feedback_form': feedback_form,
        'sms_notifications': sms_notifications,
    })


@resident_required
def submit_feedback_view(request, request_id):
    service_req = get_object_or_404(ServiceRequest, request_id=request_id)
    if service_req.resident != request.user:
        messages.error(request, "You can only submit feedback for your own requests.")
        return redirect('request_detail', request_id=request_id)

    if service_req.status not in [ServiceRequest.STATUS_COMPLETED, ServiceRequest.STATUS_CLOSED]:
        messages.error(request, "Feedback can only be provided after the service is marked Completed.")
        return redirect('request_detail', request_id=request_id)

    if hasattr(service_req, 'feedback'):
        messages.warning(request, "Feedback has already been submitted for this request.")
        return redirect('request_detail', request_id=request_id)

    if request.method == 'POST':
        form = FeedbackForm(request.POST)
        if form.is_valid():
            fb = form.save(commit=False)
            fb.request = service_req
            fb.resident = request.user
            fb.save()
            messages.success(request, "Thank you for your feedback! Your rating has been recorded.")
        else:
            messages.error(request, "Could not submit feedback. Please check the rating.")
    return redirect('request_detail', request_id=request_id)


@admin_required
def admin_feedback_list_view(request):
    feedbacks = RequestFeedback.objects.select_related(
        'request', 'resident', 'request__assigned_staff', 'request__category'
    ).all()

    search = request.GET.get('search', '').strip()
    if search:
        feedbacks = feedbacks.filter(
            Q(request__request_id__icontains=search) |
            Q(resident__username__icontains=search) |
            Q(resident__first_name__icontains=search) |
            Q(resident__last_name__icontains=search) |
            Q(comments__icontains=search)
        )

    rating_filter = request.GET.get('rating', '').strip()
    if rating_filter:
        feedbacks = feedbacks.filter(rating=rating_filter)

    staff_filter = request.GET.get('staff', '').strip()
    if staff_filter:
        feedbacks = feedbacks.filter(request__assigned_staff_id=staff_filter)

    category_filter = request.GET.get('category', '').strip()
    if category_filter:
        feedbacks = feedbacks.filter(request__category_id=category_filter)

    total_count = feedbacks.count()
    avg_val = feedbacks.aggregate(avg=Avg('rating'))['avg'] or 0.0

    star_counts = {
        5: RequestFeedback.objects.filter(rating=5).count(),
        4: RequestFeedback.objects.filter(rating=4).count(),
        3: RequestFeedback.objects.filter(rating=3).count(),
        2: RequestFeedback.objects.filter(rating=2).count(),
        1: RequestFeedback.objects.filter(rating=1).count(),
    }

    paginator = Paginator(feedbacks, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    categories = ServiceCategory.objects.filter(active=True)
    staff_members = User.objects.filter(role=User.ROLE_STAFF)

    return render(request, 'requests/admin_feedback_list.html', {
        'page_obj': page_obj,
        'total_count': total_count,
        'avg_rating': round(avg_val, 1),
        'star_counts': star_counts,
        'categories': categories,
        'staff_members': staff_members,
        'rating_filter': rating_filter,
        'staff_filter': staff_filter,
        'category_filter': category_filter,
        'search': search,
    })


@admin_required
def admin_sms_logs_view(request):
    logs = SMSNotification.objects.select_related('staff', 'request').all()

    search = request.GET.get('search', '').strip()
    if search:
        logs = logs.filter(
            Q(request__request_id__icontains=search) |
            Q(staff__username__icontains=search) |
            Q(staff__first_name__icontains=search) |
            Q(phone_number__icontains=search) |
            Q(message__icontains=search)
        )

    status_filter = request.GET.get('status', '').strip()
    if status_filter:
        logs = logs.filter(status=status_filter)

    staff_filter = request.GET.get('staff', '').strip()
    if staff_filter:
        logs = logs.filter(staff_id=staff_filter)

    total_count = logs.count()
    sent_count = SMSNotification.objects.filter(status='SENT').count()
    failed_count = SMSNotification.objects.filter(status='FAILED').count()
    pending_count = SMSNotification.objects.filter(status='PENDING').count()

    paginator = Paginator(logs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    staff_members = User.objects.filter(role=User.ROLE_STAFF)

    return render(request, 'requests/admin_sms_logs.html', {
        'page_obj': page_obj,
        'total_count': total_count,
        'sent_count': sent_count,
        'failed_count': failed_count,
        'pending_count': pending_count,
        'staff_members': staff_members,
        'status_filter': status_filter,
        'staff_filter': staff_filter,
        'search': search,
    })


@admin_required
def admin_review_request_view(request, request_id):
    service_req = get_object_or_404(ServiceRequest, request_id=request_id)
    recommendations = get_staff_recommendations(service_req.category.category_name)

    if request.method == 'POST':
        old_status = service_req.status
        old_priority = service_req.admin_priority
        form = AdminReviewForm(request.POST, instance=service_req)

        if form.is_valid():
            req_instance = form.save(commit=False)
            new_status = req_instance.status
            new_priority = req_instance.admin_priority
            priority_reason = form.cleaned_data.get('priority_change_reason', '').strip()

            # Automatic status progression if staff assigned and status is SUBMITTED or UNDER_REVIEW
            if req_instance.assigned_staff and new_status in [ServiceRequest.STATUS_SUBMITTED, ServiceRequest.STATUS_UNDER_REVIEW]:
                req_instance.status = ServiceRequest.STATUS_ASSIGNED
                new_status = ServiceRequest.STATUS_ASSIGNED

            # If completed via admin
            if new_status == ServiceRequest.STATUS_COMPLETED and not req_instance.completed_at:
                req_instance.completed_at = timezone.now()
            # If closed
            if new_status == ServiceRequest.STATUS_CLOSED and not req_instance.completed_at:
                req_instance.completed_at = timezone.now()

            req_instance.save()

            # Trigger SMS if changed to COMPLETED by Admin (Section 33)
            if new_status == ServiceRequest.STATUS_COMPLETED and old_status != ServiceRequest.STATUS_COMPLETED and req_instance.assigned_staff:
                send_completion_sms(req_instance, req_instance.assigned_staff)

            # Log priority change if changed
            if old_priority != new_priority:
                PriorityHistory.objects.create(
                    request=req_instance,
                    previous_priority=old_priority,
                    new_priority=new_priority,
                    changed_by=request.user,
                    reason=priority_reason or f"Admin verified and adjusted priority from {old_priority} to {new_priority}."
                )

            # Log status change or admin assignment in status history
            if old_status != new_status or form.cleaned_data.get('admin_remarks'):
                remark_text = form.cleaned_data.get('admin_remarks') or f"Status changed from {old_status} to {new_status}."
                if req_instance.assigned_staff:
                    remark_text += f" Assigned to staff: {req_instance.assigned_staff.get_full_name() or req_instance.assigned_staff.username} ({req_instance.assigned_staff.specialization})."
                
                RequestStatusHistory.objects.create(
                    request=req_instance,
                    previous_status=old_status,
                    new_status=new_status,
                    changed_by=request.user,
                    remarks=remark_text
                )

            messages.success(request, f"Request {req_instance.request_id} has been reviewed and updated successfully.")
            return redirect('request_detail', request_id=req_instance.request_id)
        else:
            messages.error(request, "Failed to update request. Please review the errors.")
    else:
        form = AdminReviewForm(instance=service_req)

    return render(request, 'requests/admin_review.html', {
        'service_req': service_req,
        'form': form,
        'recommendations': recommendations,
    })


@admin_required
def close_request_view(request, request_id):
    service_req = get_object_or_404(ServiceRequest, request_id=request_id)
    if service_req.status != ServiceRequest.STATUS_COMPLETED:
        messages.warning(request, "Only completed requests can be closed.")
        return redirect('request_detail', request_id=request_id)

    old_status = service_req.status
    service_req.status = ServiceRequest.STATUS_CLOSED
    if not service_req.completed_at:
        service_req.completed_at = timezone.now()
    service_req.save()

    RequestStatusHistory.objects.create(
        request=service_req,
        previous_status=old_status,
        new_status=ServiceRequest.STATUS_CLOSED,
        changed_by=request.user,
        remarks="Request verified and closed by Administrator."
    )

    messages.success(request, f"Request {service_req.request_id} closed successfully.")
    return redirect('request_detail', request_id=request_id)


@admin_required
def manage_categories_view(request):
    categories = ServiceCategory.objects.all().order_by('category_name')
    if request.method == 'POST':
        form = ServiceCategoryForm(request.POST)
        if form.is_valid():
            cat = form.save()
            messages.success(request, f"Category '{cat.category_name}' created successfully.")
            return redirect('manage_categories')
        else:
            messages.error(request, "Error adding category. Please check form errors.")
    else:
        form = ServiceCategoryForm()

    return render(request, 'requests/manage_categories.html', {
        'categories': categories,
        'form': form
    })


@admin_required
def toggle_category_view(request, category_id):
    category = get_object_or_404(ServiceCategory, id=category_id)
    category.active = not category.active
    category.save()
    state = "activated" if category.active else "deactivated"
    messages.success(request, f"Category '{category.category_name}' {state}.")
    return redirect('manage_categories')


@admin_required
def admin_sms_config_view(request):
    from django.conf import settings
    from notifications.services import send_sms, clean_indian_phone_number

    env_path = settings.BASE_DIR / '.env'
    current_key = getattr(settings, 'FAST2SMS_API_KEY', '').strip() or os.environ.get('FAST2SMS_API_KEY', '').strip()

    if request.method == 'POST':
        if 'save_api_key' in request.POST:
            new_key = request.POST.get('api_key', '').strip()
            # Save to .env
            env_path.write_text(f"FAST2SMS_API_KEY={new_key}\n", encoding='utf-8')
            os.environ['FAST2SMS_API_KEY'] = new_key
            settings.FAST2SMS_API_KEY = new_key
            current_key = new_key
            messages.success(request, "Fast2SMS API Key updated successfully! Live SMS is now active.")
            return redirect('admin_sms_config')

        elif 'send_test_sms' in request.POST:
            test_phone = request.POST.get('test_phone', '').strip()
            test_msg = request.POST.get('test_msg', 'Smart Community: Test alert message.').strip()

            success, note = send_sms(test_phone, test_msg)
            if success:
                messages.success(request, f"Test SMS sent to {test_phone}! Result: {note}")
            else:
                messages.error(request, f"Failed to send SMS to {test_phone}: {note}")
            return redirect('admin_sms_config')

    masked_key = f"******{current_key[-6:]}" if len(current_key) >= 6 else ("Configured" if current_key else "Not Configured")

    return render(request, 'requests/admin_sms_config.html', {
        'current_key': current_key,
        'masked_key': masked_key,
        'is_active': bool(current_key),
    })
