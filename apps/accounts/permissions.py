from rest_framework import permissions
from apps.accounts.models import User

class IsTenantAdmin(permissions.BasePermission):
    """Allows full access only to users with the ADMIN role."""
    def has_permission(self, request, view):
        return bool(
            request.user and 
            request.user.is_authenticated and 
            (request.user.role == User.Role.ADMIN or request.user.is_superuser)
        )

class IsTechnicianOrHigher(permissions.BasePermission):
    """Allows access to Technicians, Managers, and Admins."""
    def has_permission(self, request, view):
        return bool(
            request.user and 
            request.user.is_authenticated and 
            (request.user.role in [User.Role.ADMIN, User.Role.MANAGER, User.Role.TECHNICIAN] or request.user.is_superuser)
        )

class ReadOnlyOrManager(permissions.BasePermission):
    """Read-only access to all authenticated users; write access to Managers and Admins."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        if request.method in permissions.SAFE_METHODS:
            return True
            
        return request.user.role in [User.Role.ADMIN, User.Role.MANAGER] or request.user.is_superuser