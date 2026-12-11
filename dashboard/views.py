from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Avg
from django.utils import timezone
from accounts.models import User
from accounts.decorators import resident_required, staff_required, admin_required
from requests.models import ServiceRequest, ServiceCategory, RequestFeedback, SMSNotification
import json

def dashboard_redirect(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if request.user.is_admin_user:
        return redirect('admin_dashboard')
    elif request.user.is_staff_member:
        return redirect('staff_dashboard')
    else:
        return redirect('resident_dashboard')


@resident_required
def resident_dashboard(request):
    user = request.user
    user_requests = ServiceRequest.objects.filter(resident=user)
    
    total_count = user_requests.count()
    pending_count = user_requests.filter(status__in=['SUBMITTED', 'UNDER_REVIEW', 'ASSIGNED']).count()
    in_progress_count = user_requests.filter(status='IN_PROGRESS').count()
    completed_count = user_requests.filter(status__in=['COMPLETED', 'CLOSED']).count()
    urgent_count = user_requests.filter(admin_priority='URGENT').count()
    
    recent_requests = user_requests.order_by('-created_at')[:8]

    return render(request, 'dashboard/resident_dashboard.html', {
        'total_count': total_count,
        'pending_count': pending_count,
        'in_progress_count': in_progress_count,
        'completed_count': completed_count,
        'urgent_count': urgent_count,
        'recent_requests': recent_requests,
    })


@staff_required
def staff_dashboard(request):
    user = request.user
    assigned_qs = ServiceRequest.objects.filter(assigned_staff=user)
    
    total_assigned = assigned_qs.count()
    urgent_assigned = assigned_qs.filter(admin_priority='URGENT').exclude(status__in=['COMPLETED', 'CLOSED']).count()
    high_assigned = assigned_qs.filter(admin_priority='HIGH').exclude(status__in=['COMPLETED', 'CLOSED']).count()
    in_progress_count = assigned_qs.filter(status='IN_PROGRESS').count()
    completed_count = assigned_qs.filter(status__in=['COMPLETED', 'CLOSED']).count()

    # Staff request list sorted by Priority: Urgent -> High -> Medium -> Low, oldest first
    active_requests = assigned_qs.exclude(status__in=['COMPLETED', 'CLOSED']).priority_ordered()
    recent_completed = assigned_qs.filter(status__in=['COMPLETED', 'CLOSED']).order_by('-updated_at')[:5]

    return render(request, 'dashboard/staff_dashboard.html', {
        'total_assigned': total_assigned,
        'urgent_assigned': urgent_assigned,
        'high_assigned': high_assigned,
        'in_progress_count': in_progress_count,
        'completed_count': completed_count,
        'active_requests': active_requests,
        'recent_completed': recent_completed,
    })


@admin_required
def admin_dashboard(request):
    all_requests = ServiceRequest.objects.all()

    # Request statistics by Status
    total_requests = all_requests.count()
    submitted_count = all_requests.filter(status='SUBMITTED').count()
    under_review_count = all_requests.filter(status='UNDER_REVIEW').count()
    assigned_count = all_requests.filter(status='ASSIGNED').count()
    in_progress_count = all_requests.filter(status='IN_PROGRESS').count()
    completed_count = all_requests.filter(status='COMPLETED').count()
    closed_count = all_requests.filter(status='CLOSED').count()

    # Priority statistics
    urgent_count = all_requests.filter(admin_priority='URGENT').count()
    high_count = all_requests.filter(admin_priority='HIGH').count()
    medium_count = all_requests.filter(admin_priority='MEDIUM').count()
    low_count = all_requests.filter(admin_priority='LOW').count()

    # User statistics
    total_residents = User.objects.filter(role=User.ROLE_RESIDENT).count()
    total_staff = User.objects.filter(role=User.ROLE_STAFF).count()
    total_categories = ServiceCategory.objects.filter(active=True).count()

    # Resident Satisfaction (Section 37)
    total_feedback = RequestFeedback.objects.count()
    avg_rating_val = RequestFeedback.objects.aggregate(avg=Avg('rating'))['avg'] or 0.0
    avg_rating = round(avg_rating_val, 1)
    star_breakdown = {
        5: RequestFeedback.objects.filter(rating=5).count(),
        4: RequestFeedback.objects.filter(rating=4).count(),
        3: RequestFeedback.objects.filter(rating=3).count(),
        2: RequestFeedback.objects.filter(rating=2).count(),
        1: RequestFeedback.objects.filter(rating=1).count(),
    }

    # SMS Notifications Status (Section 37)
    sms_sent = SMSNotification.objects.filter(status='SENT').count()
    sms_pending = SMSNotification.objects.filter(status='PENDING').count()
    sms_failed = SMSNotification.objects.filter(status='FAILED').count()
    sms_total = SMSNotification.objects.count()

    # Top priority action queue (Urgent & High that are not closed)
    priority_queue = all_requests.filter(
        admin_priority__in=['URGENT', 'HIGH']
    ).exclude(status='CLOSED').priority_ordered()[:8]

    # Recent overall requests
    recent_requests = all_requests.order_by('-created_at')[:8]

    return render(request, 'dashboard/admin_dashboard.html', {
        'total_requests': total_requests,
        'submitted_count': submitted_count,
        'under_review_count': under_review_count,
        'assigned_count': assigned_count,
        'in_progress_count': in_progress_count,
        'completed_count': completed_count,
        'closed_count': closed_count,
        'urgent_count': urgent_count,
        'high_count': high_count,
        'medium_count': medium_count,
        'low_count': low_count,
        'total_residents': total_residents,
        'total_staff': total_staff,
        'total_categories': total_categories,
        'priority_queue': priority_queue,
        'recent_requests': recent_requests,
        # Feedback & SMS
        'total_feedback': total_feedback,
        'avg_rating': avg_rating,
        'star_breakdown': star_breakdown,
        'sms_sent': sms_sent,
        'sms_pending': sms_pending,
        'sms_failed': sms_failed,
        'sms_total': sms_total,
    })


@admin_required
def reports_view(request):
    all_requests = ServiceRequest.objects.all()
    total_count = all_requests.count()

    # By Category
    category_data = (
        ServiceCategory.objects.annotate(
            req_count=Count('requests'),
            avg_cat_rating=Avg('requests__feedback__rating')
        )
        .values('category_name', 'req_count', 'avg_cat_rating')
        .order_by('-req_count')
    )
    cat_labels = [c['category_name'] for c in category_data]
    cat_counts = [c['req_count'] for c in category_data]

    # By Status
    status_counts = {
        'Submitted': all_requests.filter(status='SUBMITTED').count(),
        'Under Review': all_requests.filter(status='UNDER_REVIEW').count(),
        'Assigned': all_requests.filter(status='ASSIGNED').count(),
        'In Progress': all_requests.filter(status='IN_PROGRESS').count(),
        'Completed': all_requests.filter(status='COMPLETED').count(),
        'Closed': all_requests.filter(status='CLOSED').count(),
    }

    # By Priority
    urgent_count = all_requests.filter(admin_priority='URGENT').count()
    high_count = all_requests.filter(admin_priority='HIGH').count()
    medium_count = all_requests.filter(admin_priority='MEDIUM').count()
    low_count = all_requests.filter(admin_priority='LOW').count()
    priority_data = {
        'Urgent': urgent_count,
        'High': high_count,
        'Medium': medium_count,
        'Low': low_count,
    }

    # Urgent vs Non-Urgent
    non_urgent_count = high_count + medium_count + low_count

    # Feedback & Satisfaction Metrics (Section 38)
    all_feedbacks = RequestFeedback.objects.all()
    total_feedback = all_feedbacks.count()
    avg_rating_val = all_feedbacks.aggregate(avg=Avg('rating'))['avg'] or 0.0
    avg_rating = round(avg_rating_val, 1)

    feedback_by_rating = {
        '5 Stars': all_feedbacks.filter(rating=5).count(),
        '4 Stars': all_feedbacks.filter(rating=4).count(),
        '3 Stars': all_feedbacks.filter(rating=3).count(),
        '2 Stars': all_feedbacks.filter(rating=2).count(),
        '1 Star': all_feedbacks.filter(rating=1).count(),
    }

    completed_total = all_requests.filter(status__in=['COMPLETED', 'CLOSED']).count()
    completed_with_feedback = total_feedback
    completed_without_feedback = max(0, completed_total - completed_with_feedback)

    # Staff-wise performance and ratings (Section 38)
    staff_members = User.objects.filter(role=User.ROLE_STAFF).annotate(
        assigned_total=Count('assigned_requests'),
        completed_total=Count('assigned_requests', filter=Q(assigned_requests__status__in=['COMPLETED', 'CLOSED'])),
        in_progress_total=Count('assigned_requests', filter=Q(assigned_requests__status='IN_PROGRESS')),
        staff_avg_rating=Avg('assigned_requests__feedback__rating'),
        feedback_received=Count('assigned_requests__feedback')
    ).order_by('-completed_total')

    # SMS Notifications stats (Section 38)
    sms_sent = SMSNotification.objects.filter(status='SENT').count()
    sms_failed = SMSNotification.objects.filter(status='FAILED').count()
    sms_pending = SMSNotification.objects.filter(status='PENDING').count()
    sms_total = SMSNotification.objects.count()

    # Monthly statistics for the last 6 months
    now = timezone.now()
    monthly_stats = []
    month_labels = []
    month_counts = []
    for i in range(5, -1, -1):
        m = (now.month - i - 1) % 12 + 1
        y = now.year if (now.month - i) > 0 else now.year - 1
        cnt = all_requests.filter(created_at__year=y, created_at__month=m).count()
        label = timezone.datetime(y, m, 1).strftime('%b %Y')
        monthly_stats.append({'month': label, 'count': cnt})
        month_labels.append(label)
        month_counts.append(cnt)

    return render(request, 'dashboard/reports.html', {
        'total_count': total_count,
        'category_data': category_data,
        'cat_labels_json': json.dumps(cat_labels),
        'cat_counts_json': json.dumps(cat_counts),
        'status_counts': status_counts,
        'status_labels_json': json.dumps(list(status_counts.keys())),
        'status_counts_json': json.dumps(list(status_counts.values())),
        'priority_data': priority_data,
        'urgent_count': urgent_count,
        'non_urgent_count': non_urgent_count,
        'staff_members': staff_members,
        'monthly_stats': monthly_stats,
        'month_labels_json': json.dumps(month_labels),
        'month_counts_json': json.dumps(month_counts),
        # Feedback & SMS data
        'total_feedback': total_feedback,
        'avg_rating': avg_rating,
        'feedback_by_rating': feedback_by_rating,
        'feedback_rating_labels_json': json.dumps(list(feedback_by_rating.keys())),
        'feedback_rating_counts_json': json.dumps(list(feedback_by_rating.values())),
        'completed_total': completed_total,
        'completed_with_feedback': completed_with_feedback,
        'completed_without_feedback': completed_without_feedback,
        'sms_sent': sms_sent,
        'sms_failed': sms_failed,
        'sms_pending': sms_pending,
        'sms_total': sms_total,
    })
