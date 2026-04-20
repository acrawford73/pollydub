from rest_framework import permissions


class IsReadOnly(permissions.BasePermission):
	"""
	Only allow read-only methods (GET, HEAD, OPTIONS).
	Reject POST, PUT, PATCH, DELETE.
	"""
	def has_permission(self, request, view):
		return request.method in permissions.SAFE_METHODS


class IsAdminUserForObject(permissions.IsAdminUser):
	def has_object_permission(self, request, view, obj):
		return bool(request.user and request.user.is_staff)


class AuthorModifyOrReadOnly(permissions.IsAuthenticatedOrReadOnly):
	def has_object_permission(self, request, view, obj):
		if request.method in permissions.SAFE_METHODS:
			return True
		return request.user == obj.author
