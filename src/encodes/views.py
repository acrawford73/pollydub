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

from .tasks import encode_caption_task, calculate_checksum_task
from celery import chain

from .forms import EncodeSelectTranscriptionForm, EncodeSelectTranslationForm

logger = logging.getLogger('encodes')



class EncodeQueueTranscriptionHardSubView(LoginRequiredMixin, View):
	""" Encode video with captions from the selected Transcription. """
	def get(self, request, pk):
		media = get_object_or_404(Media, pk=pk, owner=request.user)
		stt_type = Encode.SttType.TRANSCRIPTION
		subtitle_type = Encode.SubtitleType.HARDSUB
		multi = False
		# Chain tasks: encode_caption_task returns encode.id, which is passed to calculate_checksum_task
		chain(encode_caption_task.s(media.id, stt_type, subtitle_type, multi), calculate_checksum_task.s()).apply_async()
		return redirect('media-detail', pk=media.id)


class EncodeQueueTranscriptionSoftSubView(LoginRequiredMixin, View):
	""" Encode video with subtitles from the selected Transcription. """
	def get(self, request, pk):
		media = get_object_or_404(Media, pk=pk, owner=request.user)
		stt_type = Encode.SttType.TRANSCRIPTION
		subtitle_type = Encode.SubtitleType.SOFTSUB
		multi = False
		chain(encode_caption_task.s(media.id, stt_type, subtitle_type, multi), calculate_checksum_task.s()).apply_async()
		return redirect('media-detail', pk=media.id)


class EncodeQueueTranslationHardSubView(LoginRequiredMixin, View):
	""" Encode video with captions from the selected Translation. """
	def get(self, request, pk):
		media = get_object_or_404(Media, pk=pk, owner=request.user)
		stt_type = Encode.SttType.TRANSLATION
		subtitle_type = Encode.SubtitleType.HARDSUB
		multi = False
		chain(encode_caption_task.s(media.id, stt_type, subtitle_type, multi), calculate_checksum_task.s()).apply_async()
		return redirect('media-detail', pk=media.id)


class EncodeQueueTranslationSoftSubView(LoginRequiredMixin, View):
	""" Encode video with subtitles from the selected Translation. """
	def get(self, request, pk):
		media = get_object_or_404(Media, pk=pk, owner=request.user)
		stt_type = Encode.SttType.TRANSLATION
		subtitle_type = Encode.SubtitleType.SOFTSUB
		multi = False
		chain(encode_caption_task.s(media.id, stt_type, subtitle_type, multi), calculate_checksum_task.s()).apply_async()
		return redirect('media-detail', pk=media.id)


class EncodeQueueTranslationSoftSubMultiView(LoginRequiredMixin, View):
	"""
	Encode video with subtitles from multiple languages.
	Allows user to select which subtitle language to display.
	This feature is only available for English to Foreign translations.
	The user can select which subtitle language to display in their video player.
	This is a great way to bundle subtitles for multiple languages into a single video.
	Uses ffmpeg.py: insert_multi_srt_into_video()
	"""
	def get(self, request, pk):
		media = get_object_or_404(Media, pk=pk, owner=request.user)
		stt_type = Encode.SttType.TRANSLATION
		subtitle_type = Encode.SubtitleType.SOFTSUB
		multi = True
		chain(encode_caption_task.s(media.id, stt_type, subtitle_type, multi), calculate_checksum_task.s()).apply_async()
		return redirect('media-detail', pk=media.id)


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
	template_name = 'encodes/encode_delete.html'
	context_object_name = 'asset'
	success_url = reverse_lazy('media-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Encode Delete'
		return context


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

