import logging

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from django.core.cache import cache

from .models import Download
from .forms import DownloadForm

CACHE_KEY_PROGRESS = 'download:{id}:progress'

logger = logging.getLogger('downloads')


@method_decorator(ensure_csrf_cookie, name='get')
class DownloadView(LoginRequiredMixin, View):
	"""
	GET: Render download page with URL form.
	POST: Create Download record, start Celery task, return JSON with download_id.
	"""
	def get(self, request):
		form = DownloadForm()
		return render(request, 'downloads/downloads_download.html', {
			'page_title': 'Media Download',
			'form': form,
		})

	def post(self, request):
		form = DownloadForm(request.POST)
		if not form.is_valid():
			return JsonResponse({'error': 'Invalid URL'}, status=400)
		download_url = form.cleaned_data['download_url']
		download = Download.objects.create(
			owner=request.user,
			download_url=download_url,
			status=Download.Status.INITIATED,
		)
		from .tasks import download_task_ytdlp

		download_task_ytdlp.delay(str(download.id), request.user.id)
		return JsonResponse({'download_id': str(download.id)})


class DownloadStatusJSONView(LoginRequiredMixin, View):
	"""Return download status as JSON for polling."""
	def get(self, request, download_id):
		download = get_object_or_404(Download, id=download_id, owner=request.user)
		cached = cache.get(CACHE_KEY_PROGRESS.format(id=str(download_id)))
		if cached:
			payload = {
				'status': cached.get('status', download.status),
				'progress': cached.get('progress', download.progress_percentage),
				'bytes_downloaded': cached.get('bytes_downloaded', download.bytes_downloaded),
				'file_size': cached.get('file_size', download.file_size),
				'title': cached.get('title') or download.title or '',
			}
			if cached.get('error'):
				payload['error'] = cached['error']
		else:
			payload = {
				'status': download.status,
				'progress': download.progress_percentage,
				'bytes_downloaded': download.bytes_downloaded,
				'file_size': download.file_size,
				'title': download.title or '',
			}
			if download.last_error:
				payload['error'] = download.last_error
		return JsonResponse(payload)
