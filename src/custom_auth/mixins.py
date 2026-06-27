# import logging

from django.http import JsonResponse

# logger = logging.getLogger('custom_auth')



class NotSuspendedMixin:
	"""Reject requests from suspended users with a 403 JSON response."""

	def dispatch(self, request, *args, **kwargs):
		if request.user.is_authenticated and request.user.suspension:
			# logger.warning(f"Suspended user blocked from upload: user={request.user.id}")
			payload = {'error': 'Your account has been suspended.'}
			if request.user.suspension_reason_id:
				payload['suspension_reason'] = str(request.user.suspension_reason)
			return JsonResponse(payload, status=403)

		return super().dispatch(request, *args, **kwargs)
