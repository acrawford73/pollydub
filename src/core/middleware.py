from .logging_utils import apply_cached_log_levels


class DynamicLogLevelMiddleware:
	def __init__(self, get_response):
		self.get_response = get_response

	def __call__(self, request):
		apply_cached_log_levels()
		return self.get_response(request)