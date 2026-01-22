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

from files.models import Media

from .tasks import download_task_ytdlp

logger = logging.getLogger('downloads')



class DownloadView(LoginRequiredMixin, View):
	""" Integration of yt-dlp media downloader. """
	model = Media
	form_class = DownloadForm
	template = 'downloads/download.html'

	def form_valid(self, form):
		download_url = form.cleaned_data['url']
		
		# Begin downloading content with YT-DLP
		download_task_ytdlp.delay(download_url, self.request.user.id)

		return redirect('media-detail', pk=self.media.id)

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['page_title'] = 'Transcription - Select Language'
		ctx['media'] = self.media
		return ctx
