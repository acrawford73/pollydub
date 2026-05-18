import os
import uuid
import json
import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.http import JsonResponse, HttpResponseForbidden, HttpResponseBadRequest
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views import View
from django.views.generic import TemplateView, CreateView, ListView, DetailView, UpdateView, DeleteView, FormView
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.utils import timezone
from django.core.cache import caches

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView
from custom_auth.owner import OwnerTemplateView, OwnerFormView

from .models import Dub
from files.models import Media
from transcriptions.models import Transcription
from translations.models import Translation
from languages.models import Language

from celery import chain
from .tasks import dub_task, calculate_checksum_task

from .forms import DubForm


logger = logging.getLogger('dubs')


# @login_required
# def DubDownload(request, pk):
# 	""" Download Captions (SRT) """
# 	transcription = get_object_or_404(Dub, pk=pk)47
# 	segments = DubSegment.objects.filter(translation=pk).order_by('idx')
# 	captions = "\r\n\r\n".join([f"{segment.idx}\r\n{format_ts(segment.start)} --> {format_ts(segment.end)}\r\n{segment.text}" for segment in segments])
# 	response = HttpResponse(captions, content_type='text/plain')
# 	response['Content-Disposition'] = f'attachment; filename="captions_{translation.target_language}.srt"'
# 	return response


# Dub queue views need to be separated by transcription and translation.


class DubQueueView(OwnerFormView):
	"""
	Queue a dubbing task for a media. 
	Form used to select the target language.
	"""
	model = Dub
	form_class = DubForm
	template_name = "dubs/dub_form.html"

	# must check if transcription is already completed for media
	stt_type = Encode.SttType.TRANSCRIPTION

	def dispatch(self, request, *args, **kwargs):
		self.dub = get_object_or_404(Dub, pk=kwargs["pk"], owner=request.user)
		# Get dub for the media's original language ???
		dub = self.media.dubs.filter(original_language=self.media.original_language.id).first()
		if not dub or dub.status != Dub.Status.COMPLETE:
			# if transcription is not complete, show error message
			messages.error(request, "Dub hasn't been completed yet.")
			return redirect("media-detail", pk=self.media.id)
		return super().dispatch(request, *args, **kwargs)

	def form_valid(self, form):
		lang = form.cleaned_data["language"]
		chain(dub_task.s(self.media.id, self.request.user.id, lang.id, lang.language_code, voice_name_kokoro, stt_type), calculate_checksum_task.s(self.dub.id)).apply_async()
		logger.debug(f"DubQueueView, dubbing task queued: task=dub_task, media={self.media.id}, from language={self.media.original_language.language_code.upper()}, to language={lang.language_code.upper()}, user={self.request.user.id}")
		return redirect("media-detail", pk=self.media.id)

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['page_title'] = 'Dub - Select Language'
		ctx['media'] = self.media
		return ctx


class DubTaskStatusJSONView(LoginRequiredMixin, View):
	""" Return dub status as JSON. """
	def get(self, request, *args, **kwargs):
		dub_id = request.GET.get('dub')

		if not dub_id:
			logger.warning(f"DubTaskStatusJSONView, missing dub parameter: user={request.user.id}")
			return JsonResponse({'error': 'missing dub'}, status=400)

		if not uuid.UUID(dub_id).hex:
			logger.warning(f"DubTaskStatusJSONView, invalid parameter, not a valid UUID: user={request.user.id}")
			return JsonResponse({"error": "Invalid parameter, not a valid UUID"}, status=400)

		# First, read status and progress from redis cache if available
		# Second, fallback to database if not available
		dub_cache = caches['celery_tasks']
		cache_key = f"dub_status:{dub_id}:{request.user.id}"
		dub_status = dub_cache.get(cache_key)
		if dub_status:
			logger.debug(f"DubTaskStatusJSONView, status retrieved from cache: status={dub_status['status']}, media={dub_id}, user={request.user.id}")
			return JsonResponse({'status': dub_status['status'], 'progress': dub_status['progress']})

		# Return lean status
		data = {
			'status': dub_status['status'],
			'progress': dub_status['progress'],
		}
		return JsonResponse(data)


# --- TODO: on hold ---

# class DubListView(OwnerListView):
# 	model = Dub
# 	template_name = 'dubs/dub_list.html'
# 	context_object_name = 'assets'
# 	ordering = ['-created_at']

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related('media', 'owner')
# 		return qs

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Captions'
# 		return context


# class DubDetailView(OwnerDetailView):
# 	model = Dub
# 	template_name = 'dub/dub_detail.html'
# 	context_object_name = 'asset'

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related('media', 'owner', 'target_language')
# 		return qs
	
# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Dub Detail'
# 		return context


# class DubUpdateView(OwnerUpdateView):
# 	model = Dub
# 	form_class = DubForm
# 	template_name = 'dubs/dub_form.html'
# 	context_object_name = 'asset'
	
# 	def get_success_url(self):
# 		return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Dub Update'
# 		return context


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
