import json

from django.contrib import admin
from django.contrib.sessions.models import Session
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.core.cache import caches
from django.utils.timezone import now

from .models import User, UserProfile
from .models import SuspensionReason


User = get_user_model()


class SessionAdmin(admin.ModelAdmin):
	list_display = ['session_key', 'expire_date']
	readonly_fields = ['_session_data']
	exclude = ['session_data']
	date_hierarchy='expire_date'
	def _session_data(self, obj):
		return obj.get_decoded()

admin.site.register(Session, SessionAdmin)


class CustomUserAdmin(UserAdmin):
	fieldsets = (
		(None, {"fields": ("email", "password")}),
		(_("Personal info"), {"fields": ("first_name", "last_name")}),
		(
			_("Permissions"),
			{
				"fields": (
				"is_active",
				"is_staff",
				"is_superuser",
				"suspension",
				"suspension_reason",
				"suspension_start_date",
				"suspension_end_date",
				"groups",
				"user_permissions",
				)
			},
		),
		(_("Important dates"), {"fields": ("last_login", "date_joined", "api_key_created_at", "api_key_expires_at")}),
		(_("API access"), {"fields": ("api_key_set_display",)}),
	)
	readonly_fields = ("api_key_set_display",)
	add_fieldsets = (
		(
			None,
			{
			"classes": ("wide",),
			"fields": ("email", "password1", "password2"),
			},
		),
	)
	list_display = ("email", "first_name", "last_name", "is_staff", "is_active", "suspension", "api_key_set_display", "active_sessions_count", "active_sessions")
	search_fields = ("email", "first_name", "last_name")
	ordering = ("email",)

	def api_key_set_display(self, obj):
		return "Yes" if obj.api_key else "No"
	api_key_set_display.short_description = "API key set"

	# def suspension(self, obj):
	# 	return "Yes" if obj.suspension else "No"
	# suspension.short_description = "Suspended"

	def changelist_view(self, request, extra_context=None):
		response = super().changelist_view(request, extra_context=extra_context)
		try:
			cl = response.context_data['cl']
		except (AttributeError, KeyError):
			return response

		sessions_by_user = {}
		for session in Session.objects.filter(expire_date__gte=now()).only('session_key', 'session_data'):
			user_id = session.get_decoded().get('_auth_user_id')
			if user_id:
				sessions_by_user.setdefault(str(user_id), []).append(session.session_key)

		for user in cl.result_list:
			user_keys = sessions_by_user.get(str(user.id), [])
			user._active_session_keys = user_keys
			user._active_session_count = len(user_keys)

		return response

	def active_sessions_count(self, obj):
		count = getattr(obj, '_active_session_count', None)
		if count is not None:
			return str(count)
		return str(len(self.get_user_active_session_keys(obj)))

	def active_sessions(self, obj):
		keys = getattr(obj, '_active_session_keys', None)
		if keys is not None:
			return ", ".join(keys) if keys else "No active sessions"
		user_keys = self.get_user_active_session_keys(obj)
		return ", ".join(user_keys) if user_keys else "No active sessions"

	def get_user_active_session_keys(self, obj):
		keys = []
		for session in Session.objects.filter(expire_date__gte=now()).only('session_key', 'session_data'):
			user_id = session.get_decoded().get('_auth_user_id')
			if user_id and str(user_id) == str(obj.id):
				keys.append(session.session_key)
		return keys

	# def active_sessions(self, obj):
	# 	"""Retrieve active session keys from Redis for the user."""
	# 	session_cache = caches[settings.SESSION_CACHE_ALIAS]  # Get Redis cache
	# 	active_sessions = []
	# 	# Django session keys in Redis start with "session:"
	# 	for key in session_cache.iter_keys("*django.contrib.sessions.cache*"):  
	# 		session_data = session_cache.get(key)
	# 		if session_data:
	# 			try:
	# 				user_id = session_data.get("_auth_user_id")  # Extract user ID
	# 				if str(user_id) == str(obj.id):
	# 					active_sessions.append(key.replace(":1:django.contrib.sessions.cache", ""))
	# 			except Exception:
	# 				continue  # Ignore invalid session data
	# 	return ", ".join(active_sessions) if active_sessions else "No active sessions"

	active_sessions_count.short_description = "Session Count"
	active_sessions.short_description = "Active Sessions"

#admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


class UserProfileAdmin(admin.ModelAdmin):
	list_display = ['user', 'profanity_filter']
	search_fields = ['user__email']
	list_filter = ['profanity_filter']
	readonly_fields = ['id']

admin.site.register(UserProfile, UserProfileAdmin)


class SuspensionReasonAdmin(admin.ModelAdmin):
	list_display = ['reason', 'description']
	search_fields = ['reason']
	readonly_fields = ['id']
	class Meta:
		model = SuspensionReason

admin.site.register(SuspensionReason, SuspensionReasonAdmin)
