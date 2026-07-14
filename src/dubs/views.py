import uuid
import logging

from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.http import JsonResponse, HttpResponseForbidden, HttpResponseBadRequest, Http404, HttpResponseRedirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views import View
from django.views.generic import DeleteView, FormView
from django.core.cache import caches

from custom_auth.owner import OwnerDeleteView, OwnerFormView

from .models import Dub
from files.models import Media

from files.utils.storage import attachment_download_url

from .forms import DubSelectTranslationForm


logger = logging.getLogger('dubs')


class DubQueueView(OwnerFormView):
	"""
	Queue dubbing tasks for a media from the Dubs tab checklist form.
	POST /dubs/<media_uuid>/queue/
	"""
	form_class = DubSelectTranslationForm
	http_method_names = ['get', 'post']
	context_object_name = 'asset'

	def dispatch(self, request, *args, **kwargs):
		self.media = get_object_or_404(Media, pk=kwargs['pk'], owner=request.user)
		return super().dispatch(request, *args, **kwargs)

	def get(self, request, *args, **kwargs):
		return redirect('media-detail', pk=self.media.pk)

	def get_form_kwargs(self):
		kwargs = super().get_form_kwargs()
		kwargs['media'] = self.media
		return kwargs

	def form_valid(self, form):
		queued = 0
		from .tasks import dub_task

		for lang, voice in form.cleaned_data['selections']:

			dub_task.delay(self.media.id, self.request.user.id, lang.id, lang.language_code, voice.id)
			# Extract the raw audio from the original media file and generate a dub audio file
			# chain(extract_audio_raw.s(media.id), dub_task.s(self.media.id, self.request.user.id, lang.id, lang.language_code, voice.id)).apply_async()
			
			logger.debug(f"DubQueueView, dubbing task queued: task=dub_task, target_language={lang.language_code}, voice={voice.voice_name_kokoro}, media={self.media.id}, user={self.request.user.id}")
			queued += 1
		
		if queued == 1:
			messages.success(self.request, f'Queued audio dub for {lang.language_name} ({lang.language_code.upper()}).')
		elif queued > 1:
			messages.success(self.request, f'Queued audio dubs for {queued} languages.')
		return redirect(reverse('media-detail', kwargs={'pk': self.media.pk}) + '#nav-dubs')

	def form_invalid(self, form):
		for error in form.non_field_errors():
			messages.error(self.request, error)
		for errors in form.errors.values():
			for error in errors:
				messages.error(self.request, error)
		return redirect(reverse('media-detail', kwargs={'pk': self.media.pk}) + '#nav-dubs')


class DubTaskStatusJSONView(LoginRequiredMixin, View):
	""" Return dub status as JSON. """
	def get(self, request, *args, **kwargs):
		dub = get_object_or_404(Dub, pk=kwargs['pk'], owner=request.user)
		dub_id = str(dub.id)

		dub_cache = caches['celery_tasks_long']
		cache_key = f"dub_status:{dub_id}:{request.user.id}"
		dub_status = dub_cache.get(cache_key)

		if not dub_status:
			logger.warning(f"DubTaskStatusJSONView, status not available: dub={dub_id}, user={request.user.id}")
			return HttpResponseBadRequest('Status not available')

		logger.debug(f"DubTaskStatusJSONView, status retrieved from cache: status={dub_status['status']}, dub={dub_id}, user={request.user.id}")
		return JsonResponse({'status': dub_status['status'], 'progress': dub_status['progress']})


@login_required
def DubDownloadPreviewView(request, pk):
	"""Redirect to a presigned URL that forces the browser to download the dub preview MP3."""
	dub = get_object_or_404(Dub, pk=pk, owner=request.user)
	if not dub.dub_file_preview or not dub.dub_file_preview.name:
		raise Http404
	return HttpResponseRedirect(attachment_download_url(dub.dub_file_preview))


@login_required
def DubDownloadView(request, pk):
	"""Redirect to a presigned URL that forces the browser to download the dub AAC file."""
	dub = get_object_or_404(Dub, pk=pk, owner=request.user)
	if not dub.dub_file or not dub.dub_file.name:
		raise Http404
	return HttpResponseRedirect(attachment_download_url(dub.dub_file))


# class DubListView(OwnerListView):
#   model = Dub
#   template_name = 'dubs/dub_list.html'
#   context_object_name = 'assets'
#   ordering = ['-created_at']

#   def get_queryset(self):
#       qs = super().get_queryset()
#       qs = qs.select_related('media', 'owner')
#       return qs

#   def get_context_data(self, **kwargs):
#       context = super().get_context_data(**kwargs)
#       context['page_title'] = 'Captions'
#       return context


# class DubDetailView(OwnerDetailView):
#   model = Dub
#   template_name = 'dub/dub_detail.html'
#   context_object_name = 'asset'

#   def get_queryset(self):
#       qs = super().get_queryset()
#       qs = qs.select_related('media', 'owner', 'target_language')
#       return qs
    
#   def get_context_data(self, **kwargs):
#       context = super().get_context_data(**kwargs)
#       context['page_title'] = 'Dub Detail'
#       return context


# class DubUpdateView(OwnerUpdateView):
#   model = Dub
#   form_class = DubForm
#   template_name = 'dubs/dub_form.html'
#   context_object_name = 'asset'
    
#   def get_success_url(self):
#       return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})

#   def get_context_data(self, **kwargs):
#       context = super().get_context_data(**kwargs)
#       context['page_title'] = 'Dub Update'
#       return context


class DubDeleteView(OwnerDeleteView):
	""" Delete a dub and the associated dub file. """
	model = Dub
	template_name = 'dubs/dub_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Dub Delete'
		return context
