from rest_framework.permissions import BasePermission


from .models import User


class HasRole(BasePermission):
    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in self.allowed_roles)


class IsAdmin(HasRole):
    allowed_roles = (User.Role.ADMIN,)


class IsAuditorOrAdmin(HasRole):  # dashboard
    allowed_roles = (User.Role.AUDITOR, User.Role.ADMIN)


class IsTechnicianOrAdmin(HasRole):  # load / unload
    allowed_roles = (User.Role.TECHNICIAN, User.Role.ADMIN)