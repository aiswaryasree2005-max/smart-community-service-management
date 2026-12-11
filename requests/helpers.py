import re
from django.db.models import Max
from .models import ServiceRequest
from accounts.models import User

def generate_request_id():
    """Generates sequential ID like REQ1001, REQ1024, etc."""
    last_req = ServiceRequest.objects.order_by('-id').first()
    if not last_req:
        return "REQ1001"
    
    # Try parsing number from request_id
    match = re.search(r'REQ(\d+)', last_req.request_id)
    if match:
        next_num = int(match.group(1)) + 1
        # Ensure we don't collide
        while ServiceRequest.objects.filter(request_id=f"REQ{next_num}").exists():
            next_num += 1
        return f"REQ{next_num}"
    
    # Fallback to DB id
    return f"REQ{1000 + last_req.id + 1}"


def get_staff_recommendations(category_name):
    """
    Returns a list of active staff members enriched with:
    - is_match: True if specialization matches the category
    - active_assigned: Count of ASSIGNED + IN_PROGRESS tasks
    - availability: 'Available' if count < 3 else 'Busy'
    Sorted so that matching specialists with lower workloads appear at the top.
    """
    staff_members = User.objects.filter(role=User.ROLE_STAFF, is_active=True)
    cat_lower = (category_name or '').lower()
    
    recommendations = []
    for staff in staff_members:
        spec_lower = (staff.specialization or '').lower()
        # Direct or partial match
        is_match = (
            cat_lower in spec_lower or 
            spec_lower in cat_lower or 
            (cat_lower.startswith('plumb') and 'plumb' in spec_lower) or
            (cat_lower.startswith('elect') and 'elect' in spec_lower) or
            (cat_lower.startswith('water') and ('water' in spec_lower or 'pump' in spec_lower or 'plumb' in spec_lower)) or
            (cat_lower.startswith('garb') and ('sanit' in spec_lower or 'clean' in spec_lower or 'garb' in spec_lower)) or
            (cat_lower.startswith('secur') and 'secur' in spec_lower) or
            (cat_lower.startswith('street') and ('light' in spec_lower or 'elect' in spec_lower)) or
            (cat_lower.startswith('road') and ('civil' in spec_lower or 'road' in spec_lower))
        )
        
        active_count = staff.assigned_requests.filter(status__in=['ASSIGNED', 'IN_PROGRESS']).count()
        completed_count = staff.assigned_requests.filter(status='COMPLETED').count()
        
        availability = "Available" if active_count < 3 else "Busy"
        
        recommendations.append({
            'staff': staff,
            'specialization': staff.specialization or 'General Maintenance',
            'active_count': active_count,
            'completed_count': completed_count,
            'availability': availability,
            'is_match': is_match,
        })
    
    # Sort order:
    # 1. Matching specialization first
    # 2. Least active tasks first
    # 3. Available before Busy
    recommendations.sort(key=lambda x: (not x['is_match'], x['active_count'], x['availability'] == 'Busy'))
    return recommendations
