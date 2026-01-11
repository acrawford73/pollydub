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
from django.conf import settings
from django.utils import timezone
from django.core.cache import caches

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView
from custom_auth.owner import OwnerTemplateView, OwnerFormView

from .models import Encode
from files.models import Media
from transcriptions.models import Transcription
from translations.models import Translation
from dubs.models import Dub
from languages.models import Language

from .tasks import encode_caption_task, encode_subtitle_task

from .forms import EncodeSelectTranscriptionForm, EncodeSelectTranslationForm

logger = logging.getLogger(__name__)



class EncodeQueueTranscriptionCaptionsView(OwnerFormView):
	""" Encode video with captions from the selected Transcription """
	model = Media
	form_class = EncodeSelectTranscriptionForm
	template_name = 'encodes/encode_form.html'

	def dispatch(self, request, *args, **kwargs):
		self.media = get_object_or_404(Media, pk=kwargs['pk'], owner=request.user)
		# Get transcription for the media's original language (remember there is only one transcription per media)
		transcription = self.media.captions.filter(original_language=self.media.original_language.id).first()
		#translation = self.media.translations.filter(target_language=self.media.original_language.id).first()
		if not transcription or transcription.status != Transcription.Status.COMPLETE:
			messages.error(request, "Transcription hasn't been completed yet.")
			return redirect('media-detail', pk=self.media.id)
		# elif not translation or translation.status != Translation.Status.COMPLETE:
		# 	messages.error(request, "Translation hasn't been completed yet.")
		# 	return redirect("media-detail", pk=self.media.id)
		return super().dispatch(request, *args, **kwargs)
	
	def form_valid(self, form):
		lang = form.cleaned_data['language']
		encode_caption_task.delay(str(self.media.id), self.request.user.id, lang.language_code)
		logger.debug(f"EncodeQueueView, queueing encode task: media={self.media.id}, user={self.request.user.id}")
		return redirect('media-detail', pk=self.media.id)

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['media'] = self.media
		ctx['encode_mode'] = True
		ctx['page_title'] = 'Encode Queue: Captions'
		return ctx


class EncodeQueueTranscriptionSubtitlesView(OwnerFormView):
	""" Encode video with subtitles from the selected Transcription """
	model = Media
	form_class = EncodeSelectTranscriptionForm
	template_name = 'encodes/encode_form.html'

	def dispatch(self, request, *args, **kwargs):
		self.media = get_object_or_404(Media, pk=kwargs['pk'], owner=request.user)
		transcription = self.media.captions.filter(original_language=self.media.original_language.id).first()
		if not transcription or transcription.status != Transcription.Status.COMPLETE:
			messages.error(request, "Transcription hasn't been completed yet.")
			return redirect('media-detail', pk=self.media.id)
		return super().dispatch(request, *args, **kwargs)
	
	def form_valid(self, form):
		lang = form.cleaned_data['language']
		encode_subtitle_task.delay(str(self.media.id), self.request.user.id)
		return redirect('media-detail', pk=self.media.id)

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['media'] = self.media
		ctx['encode_mode'] = True
		ctx['page_title'] = 'Encode Queue: Subtitles'
		return ctx


class EncodeQueueTranslationCaptionsView(OwnerFormView):
	""" Encode video with captions from the selected Translation """
	model = Media
	form_class = EncodeSelectTranslationForm
	template_name = 'encodes/encode_form.html'

	def form_valid(self, form):
		lang = form.cleaned_data['language']
		encode_caption_task.delay(str(self.media.id), self.request.user.id)
		return redirect('media-detail', pk=self.media.id)

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['media'] = self.media
		ctx['encode_mode'] = True
		ctx['page_title'] = 'Encode Queue: Captions'
		return ctx


class EncodeQueueTranslationSubtitlesView(OwnerFormView):
	""" Encode video with subtitles from the selected Translation """
	model = Media
	form_class = EncodeSelectTranslationForm
	template_name = 'encodes/encode_form.html'

	def form_valid(self, form):
		lang = form.cleaned_data['language']
		encode_subtitle_task.delay(str(self.media.id), self.request.user.id)
		return redirect('media-detail', pk=self.media.id)

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['media'] = self.media
		ctx['encode_mode'] = True
		ctx['page_title'] = 'Encode Queue: Subtitles'
		return ctx


class EncodeListView(OwnerListView):
	model = Encode
	template_name = 'encodes/encode_list.html'
	context_object_name = 'assets'
	paginate_by = 10
	ordering = ['-created_at']

	def get_queryset(self):
		return Encode.objects.filter(media__owner=self.request.user).select_related('media', 'owner')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Encode List'
		return context


class EncodeDetailView(OwnerDetailView):
	model = Encode
	template_name = 'encodes/encode_detail.html'
	context_object_name = 'asset'

	def get_queryset(self):
		return Encode.objects.filter(media__owner=self.request.user).select_related('media', 'owner')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Encode Detail'
		return context


class EncodeDeleteView(OwnerDeleteView):
	model = Encode
	template_name = 'encodes/encode_confirm_delete.html'
	context_object_name = 'asset'
	success_url = reverse_lazy('media-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Encode Delete'
		return context


# TODO - EncodeTriggerProcessView must be separated for transcribed or translated media
# This needs to be based owner. Any queries must select_related the owner.
# class EncodeTriggerProcessView(LoginRequiredMixin, View):
# 	"""
# 	Manual trigger to re-run pipeline for a video.
# 	Example: POST /encodes/uuid/trigger/
# 	"""
# 	def post(self, request, pk):
# 		logger.debug(f"EncodeTriggerProcessView POST request received: media={pk}, user={request.user.id}")

# 		try:
# 			media = get_object_or_404(Media, pk=pk, owner=request.user)
# 			logger.debug(f"Media retrieved for processing: media={media.id}, user={request.user.id}")
# 		except Media.DoesNotExist:
# 			logger.warning(f"EncodeTriggerProcessView failed, media not found: media={pk}, user={request.user.id}")
# 			return JsonResponse({"error": "not found"}, status=404)

# 		# check if media has a transcription in COMPLETE status
# 		transcription = Transcription.objects.filter(media=media, status=Transcription.Status.COMPLETE).first()
# 		if not transcription:
# 			logger.warning(f"EncodeTriggerProcessView failed, Media has no Transcription completed yet: media={media.id}, user={request.user.id}")
# 			return JsonResponse({"error": "Media has no Transcription in completed yet"}, status=400)

# 		try:
# 			# encode task only
# 			process_media_pipeline.delay(str(media.id))
# 			# let the user select language for translations and encodes later on detail page

# 			logger.debug(f"EncodeTriggerProcessView, triggered media pipeline: media={media.id}, user={request.user.id}")
# 			return JsonResponse({'status': 'Processing'}, status=202)
# 		except Exception as e:
# 			logger.exception(f"Error triggering task pipeline: media={media.id}, user={request.user.id}, error='{e}'")
# 			return JsonResponse({'status': 'Failed', 'error': 'Failed to trigger media pipeline task'}, status=500)


class EncodeTaskStatusJSONView(LoginRequiredMixin, View):
	def get(self, request, *args, **kwargs):
	# For a real app???, you can store progress events in Redis keyed by media id.
	# Change this to use Redis cache instead of database queries
		encode_id = request.GET.get('encode')

		if not encode_id:
			logger.warning(f"EncodeTaskStatusJSONView, missing encode parameter: user={request.user.id}")
			return JsonResponse({'error': 'missing video'}, status=400)

		if not uuid.UUID(encode_id).hex:
			logger.warning(f"EncodeTaskStatusJSONView, invalid parameter, not a valid UUID: user={request.user.id}")
			return JsonResponse({"error": "Invalid parameter, not a valid UUID"}, status=400)

		# First, read status and progress from redis cache if available
		# Second, fallback to database if not available
		encode_cache = caches['celery_tasks']
		cache_key = f"encode_status:{encode_id}:{request.user.id}"
		encode_status = encode_cache.get(cache_key)
		if encode_status:
			logger.debug(f"EncodeTaskStatusJSONView, status retrieved from cache: status={encode_status['status']}, media={encode_id}, user={request.user.id}")
			return JsonResponse({'status': encode_status['status'], 'progress': encode_status['progress']})

		# Return lean status
		data = {
			'status': encode_status['status'],
			'progress': encode_status['progress'],
		}
		return JsonResponse(data)

