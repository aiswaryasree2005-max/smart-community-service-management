from django.db import models
from django.conf import settings
from django.utils import timezone
from django.db.models import Case, When, Value, IntegerField

class ServiceCategory(models.Model):
    category_name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Service Categories"
        ordering = ['category_name']

    def __str__(self):
        return self.category_name


class ServiceRequestQuerySet(models.QuerySet):
    def priority_ordered(self):
        """
        Orders by priority: URGENT (1), HIGH (2), MEDIUM (3), LOW (4)
        Within the same priority, sorts by oldest first (created_at ASC)
        """
        return self.annotate(
            priority_rank=Case(
                When(admin_priority='URGENT', then=Value(1)),
                When(admin_priority='HIGH', then=Value(2)),
                When(admin_priority='MEDIUM', then=Value(3)),
                When(admin_priority='LOW', then=Value(4)),
                default=Value(5),
                output_field=IntegerField()
            )
        ).order_by('priority_rank', 'created_at')


class ServiceRequest(models.Model):
    PRIORITY_LOW = 'LOW'
    PRIORITY_MEDIUM = 'MEDIUM'
    PRIORITY_HIGH = 'HIGH'
    PRIORITY_URGENT = 'URGENT'

    PRIORITY_CHOICES = [
        (PRIORITY_LOW, 'Low'),
        (PRIORITY_MEDIUM, 'Medium'),
        (PRIORITY_HIGH, 'High'),
        (PRIORITY_URGENT, 'Urgent'),
    ]

    STATUS_SUBMITTED = 'SUBMITTED'
    STATUS_UNDER_REVIEW = 'UNDER_REVIEW'
    STATUS_ASSIGNED = 'ASSIGNED'
    STATUS_IN_PROGRESS = 'IN_PROGRESS'
    STATUS_COMPLETED = 'COMPLETED'
    STATUS_CLOSED = 'CLOSED'

    STATUS_CHOICES = [
        (STATUS_SUBMITTED, 'Submitted'),
        (STATUS_UNDER_REVIEW, 'Under Review'),
        (STATUS_ASSIGNED, 'Assigned'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_CLOSED, 'Closed'),
    ]

    request_id = models.CharField(max_length=25, unique=True, db_index=True)
    resident = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submitted_requests'
    )
    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.PROTECT,
        related_name='requests'
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    image = models.ImageField(upload_to='requests/%Y/%m/', blank=True, null=True)
    
    reported_priority = models.CharField(
        max_length=15,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_MEDIUM,
        help_text="Priority selected by the resident when filing complaint"
    )
    admin_priority = models.CharField(
        max_length=15,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_MEDIUM,
        help_text="Priority verified/confirmed by Administrator"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_SUBMITTED,
        db_index=True
    )
    assigned_staff = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_requests',
        limit_choices_to={'role': 'STAFF'}
    )
    admin_remarks = models.TextField(blank=True, default='')
    staff_remarks = models.TextField(blank=True, default='')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    objects = ServiceRequestQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.request_id} - {self.title} ({self.get_status_display()})"

    @property
    def reported_priority_badge(self):
        badges = {
            'LOW': 'bg-secondary',
            'MEDIUM': 'bg-info text-dark',
            'HIGH': 'bg-warning text-dark',
            'URGENT': 'bg-danger',
        }
        return badges.get(self.reported_priority, 'bg-secondary')

    @property
    def admin_priority_badge(self):
        badges = {
            'LOW': 'bg-secondary',
            'MEDIUM': 'bg-info text-dark',
            'HIGH': 'bg-warning text-dark',
            'URGENT': 'bg-danger',
        }
        return badges.get(self.admin_priority, 'bg-secondary')

    @property
    def status_badge(self):
        badges = {
            'SUBMITTED': 'bg-secondary',
            'UNDER_REVIEW': 'bg-info text-dark',
            'ASSIGNED': 'bg-primary',
            'IN_PROGRESS': 'bg-warning text-dark',
            'COMPLETED': 'bg-success',
            'CLOSED': 'bg-dark',
        }
        return badges.get(self.status, 'bg-secondary')

    def save(self, *args, **kwargs):
        # Default admin_priority to reported_priority if not set
        if not self.admin_priority:
            self.admin_priority = self.reported_priority
        super().save(*args, **kwargs)


class RequestStatusHistory(models.Model):
    request = models.ForeignKey(
        ServiceRequest,
        on_delete=models.CASCADE,
        related_name='status_history'
    )
    previous_status = models.CharField(max_length=30)
    new_status = models.CharField(max_length=30)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    remarks = models.TextField(blank=True, default='')
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.request.request_id}: {self.previous_status} -> {self.new_status} at {self.timestamp.strftime('%d-%b %H:%M')}"


class PriorityHistory(models.Model):
    request = models.ForeignKey(
        ServiceRequest,
        on_delete=models.CASCADE,
        related_name='priority_history'
    )
    previous_priority = models.CharField(max_length=20)
    new_priority = models.CharField(max_length=20)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    reason = models.TextField(blank=True, default='')
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.request.request_id} priority changed: {self.previous_priority} -> {self.new_priority}"


class RequestFeedback(models.Model):
    RATING_CHOICES = [
        (1, '1 - Very Poor'),
        (2, '2 - Poor'),
        (3, '3 - Average'),
        (4, '4 - Good'),
        (5, '5 - Excellent'),
    ]

    request = models.OneToOneField(
        ServiceRequest,
        on_delete=models.CASCADE,
        related_name='feedback'
    )
    resident = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feedbacks'
    )
    rating = models.PositiveSmallIntegerField(
        choices=RATING_CHOICES,
        help_text="Resident rating from 1 to 5 stars"
    )
    comments = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Feedback for {self.request.request_id} - {self.rating}/5 stars"

    @property
    def stars_display(self):
        return '?' * self.rating + '?' * (5 - self.rating)

    @property
    def rating_badge(self):
        if self.rating >= 4:
            return 'bg-success'
        elif self.rating == 3:
            return 'bg-info text-dark'
        else:
            return 'bg-danger'


class SMSNotification(models.Model):
    TYPE_COMPLETED = 'REQUEST_COMPLETED'
    TYPE_ASSIGNED = 'REQUEST_ASSIGNED'
    TYPE_OTHER = 'OTHER'

    NOTIFICATION_TYPE_CHOICES = [
        (TYPE_COMPLETED, 'Request Completed'),
        (TYPE_ASSIGNED, 'Request Assigned'),
        (TYPE_OTHER, 'Other'),
    ]

    STATUS_SENT = 'SENT'
    STATUS_FAILED = 'FAILED'
    STATUS_PENDING = 'PENDING'

    STATUS_CHOICES = [
        (STATUS_SENT, 'Sent'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_PENDING, 'Pending'),
    ]

    staff = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sms_notifications',
        null=True,
        blank=True
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_sms_notifications',
        null=True,
        blank=True
    )
    request = models.ForeignKey(
        ServiceRequest,
        on_delete=models.CASCADE,
        related_name='sms_notifications'
    )
    phone_number = models.CharField(max_length=25)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=30,
        choices=NOTIFICATION_TYPE_CHOICES,
        default=TYPE_COMPLETED
    )
    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.notification_type} SMS to {self.masked_phone} ({self.status})"

    @property
    def masked_phone(self):
        raw = (self.phone_number or '').strip()
        digits = [c for c in raw if c.isdigit()]
        if len(digits) >= 4:
            last4 = ''.join(digits[-4:])
            return f"******{last4}"
        return "******"

    @property
    def status_badge(self):
        if self.status == 'SENT':
            return 'bg-success'
        elif self.status == 'PENDING':
            return 'bg-warning text-dark'
        else:
            return 'bg-danger'
