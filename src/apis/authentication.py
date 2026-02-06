from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.utils import timezone
from rest_framework import authentication
from rest_framework import exceptions

User = get_user_model()


class APIKeyAuthentication(authentication.BaseAuthentication):
	"""
	Authenticate using the user's API key from Authorization header or X-Api-Key.
	Refuses API key auth over HTTP in production (when DEBUG is False).
	"""
	keyword_bearer = 'Bearer'
	keyword_api_key = 'Api-Key'
	header_api_key = 'HTTP_X_API_KEY'

	def authenticate(self, request):
		if not request.is_secure() and not settings.DEBUG:
			raise exceptions.AuthenticationFailed(
				'API key authentication over HTTP is not allowed in production. Use HTTPS.'
			)
		raw_key = self._get_key(request)
		if not raw_key:
			return None
		user = self._authenticate_key(raw_key)
		if user is None:
			raise exceptions.AuthenticationFailed('Invalid or expired API key.')
		return (user, raw_key)

	def _get_key(self, request):
		auth = request.META.get('HTTP_AUTHORIZATION')
		if auth:
			parts = auth.split()
			if len(parts) == 2:
				if parts[0] == self.keyword_bearer:
					return parts[1]
				if parts[0] == self.keyword_api_key:
					return parts[1]
		return request.META.get(self.header_api_key)

	def _authenticate_key(self, raw_key):
		users = User.objects.filter(api_key__isnull=False).exclude(api_key='')
		now = timezone.now()
		for user in users:
			if user.api_key_expires_at and now > user.api_key_expires_at:
				continue
			if check_password(raw_key, user.api_key):
				return user
		return None
