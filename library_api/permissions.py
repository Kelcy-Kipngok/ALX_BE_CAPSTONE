from rest_framework import permissions

class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Custom permission:
    - Admin users can create, update, delete.
    - Regular users have read-only access.
    - Supports object-level checks if needed.
    """

    def has_permission(self, request, view):
        # Safe methods are allowed for everyone
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write methods only allowed for staff/admin users
        return request.user and request.user.is_authenticated and request.user.is_staff

    def has_object_permission(self, request, view, obj):
        """
        Object-level permission:
        Admins can do anything.
        Read-only for non-admins.
        """
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated and request.user.is_staff
