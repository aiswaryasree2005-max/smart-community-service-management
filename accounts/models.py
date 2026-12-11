from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    ROLE_RESIDENT = 'RESIDENT'
    ROLE_STAFF = 'STAFF'
    ROLE_ADMIN = 'ADMIN'
    
    ROLE_CHOICES = [
        (ROLE_RESIDENT, 'Resident'),
        (ROLE_STAFF, 'Maintenance Staff'),
        (ROLE_ADMIN, 'Administrator'),
    ]

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_RESIDENT,
        help_text="User role in the community platform"
    )
    phone = models.CharField(max_length=20, blank=True, null=True, help_text="Contact telephone number")
    address = models.TextField(blank=True, null=True, help_text="Flat/Villa/Door No, Block, Street")
    specialization = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Primary technical specialization for staff (e.g., Plumbing, Electrical, Cleaning)"
    )

    class Meta:
        ordering = ['-date_joined']

    def __str__(self):
        full = self.get_full_name().strip()
        name = full if full else self.username
        return f"{name} ({self.get_role_display()})"

    @property
    def is_resident(self):
        return self.role == self.ROLE_RESIDENT

    @property
    def is_staff_member(self):
        return self.role == self.ROLE_STAFF

    @property
    def is_admin_user(self):
        return self.role == self.ROLE_ADMIN or self.is_superuser

    def get_assigned_workload(self):
        """Returns active requests count (Assigned or In Progress)"""
        if not self.is_staff_member:
            return 0
        return self.assigned_requests.filter(status__in=['ASSIGNED', 'IN_PROGRESS']).count()

    def get_availability_status(self):
        """Guidance availability based on current active workload"""
        count = self.get_assigned_workload()
        if count >= 4:
            return 'Busy'
        elif count >= 2:
            return 'Moderate'
        return 'Available'
