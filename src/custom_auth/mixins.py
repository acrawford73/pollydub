import logging

from django.http import JsonResponse

logger = logging.getLogger('custom_auth')


def suspended_user_json_response(user):
	payload = {'error': 'Your account has been suspended.'}
	if user.suspension_reason_id:
		payload['suspension_reason'] = str(user.suspension_reason)
	return JsonResponse(payload, status=403)


class NotSuspendedMixin:
	"""Reject requests from suspended users with a 403 JSON response."""

	def dispatch(self, request, *args, **kwargs):
		if request.user.is_authenticated and request.user.suspension:
			logger.warning(f"Suspended user blocked from upload: user={request.user.id}")
			return suspended_user_json_response(request.user)
		return super().dispatch(request, *args, **kwargs)
