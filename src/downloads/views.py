import logging

from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.http import HttpResponseForbidden, HttpResponseBadRequest
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.views.generic import TemplateView, CreateView, ListView, DetailView, UpdateView, DeleteView, FormView
from django.conf import settings
from django.utils import timezone
from django.utils.decorators import method_decorator

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView
from custom_auth.owner import OwnerTemplateView, OwnerFormView

from .models import Download
from .forms import DownloadForm
from files.models import Media

from .tasks import download_task_ytdlp

logger = logging.getLogger('downloads')



class DownloadView(LoginRequiredMixin, View):
	""" 
	Integration of yt-dlp media downloader.
	Initiates the yt-dlp download task for a single download_url.
	"""
	model = Download
	form_class = DownloadForm
	template = 'downloads/download.html'
	context_object_name = 'asset'

	def form_valid(self, form):
		download_url = form.cleaned_data['download_url']
		
		# Begin downloading content with YT-DLP
		download_task_ytdlp.delay(download_url, self.request.user.id)

		return redirect('media-list')

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['page_title'] = 'Media Download'
		ctx['asset'] = self.asset
		return ctx


class DownloadCompleteView(LoginRequiredMixin, View):
	""" View to display the completion of a download. """
	model = Download
	template = 'downloads/download_complete.html'
	context_object_name = 'asset'

	def get(self, request, pk):
		download = get_object_or_404(Download, pk=pk)
		return render(request, self.template, {'download': download})

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['page_title'] = 'Download Complete'
		ctx['asset'] = self.asset
		return ctx


class DownloadStatusView(LoginRequiredMixin, View):
	""" View to display the status of a single download. """
	model = Download
	template = 'downloads/download_status.html'
	context_object_name = 'asset'

	def get(self, request, pk):
		download = get_object_or_404(Download, pk=pk)
		progress = download.progress
		return render(request, self.template, {'progress': progress, 'download': download})

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['page_title'] = 'Download Status'
		ctx['progress'] = self.progress
		ctx['asset'] = self.asset
		return ctx


class DownloadStatusJSONView(LoginRequiredMixin, View):
	""" View to display the status of a single download in JSON format. """
	model = Download
	template = 'downloads/download_status.json'
	context_object_name = 'asset'

	def get(self, request, pk):
		download = get_object_or_404(Download, pk=pk)
		progress = download.progress
		return JsonResponse({'progress': progress, 'asset': asset})
