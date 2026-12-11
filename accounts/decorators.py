from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.core.exceptions import PermissionDenied

def role_required(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, "Please log in to access this page.")
                return redirect('login')
            if request.user.is_superuser or request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, "You do not have permission to access that resource.")
            return redirect('dashboard_redirect')
        return _wrapped_view
    return decorator

def resident_required(view_func):
    return role_required(['RESIDENT'])(view_func)

def staff_required(view_func):
    return role_required(['STAFF'])(view_func)

def admin_required(view_func):
    return role_required(['ADMIN'])(view_func)
