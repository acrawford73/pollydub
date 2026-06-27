import os
import uuid
import json
import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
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

from celery import chain
from .tasks import encode_caption_task, encode_caption_dub_task, calculate_checksum_task

from .models import Encode
from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription
from translations.models import Translation

from encodes.utils.queues import queue_transcription_encode, queue_translation_encode, queue_translation_encode_multisub
from encodes.utils.queues import queue_translation_encode_dub, queue_translation_encode_multisub_dub

from .forms import EncodeSelectTranscriptionForm, EncodeSelectTranslationForm

logger = logging.getLogger('encodes')



def redirect_encode_form_errors(request, media, form):
	""" Redirect to the encode form with error messages. """
	for error in form.non_field_errors():
		messages.error(request, error)
	for errors in form.errors.values():
		for error in errors:
			messages.error(request, error)
	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')


# Transcription: Subtitles only

class EncodeQueueTranscriptionHardSubView(LoginRequiredMixin, View):
	""" Encode video with captions from the selected Transcription. """
	subtitle_type = Encode.SubtitleType.HARDSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		return queue_transcription_encode(request, pk, self.subtitle_type)


class EncodeQueueTranscriptionSoftSubView(LoginRequiredMixin, View):
	""" Encode video with subtitles from the selected Transcription. """
	subtitle_type = Encode.SubtitleType.SOFTSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		return queue_transcription_encode(request, pk, self.subtitle_type)


# Translations: Subtitles only

class EncodeQueueTranslationHardSubView(LoginRequiredMixin, View):
	""" Encode video with captions and dubsfrom the selected Translation. """
	subtitle_type = Encode.SubtitleType.HARDSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		return queue_translation_encode(request, pk, self.subtitle_type)


class EncodeQueueTranslationSoftSubView(LoginRequiredMixin, View):
	""" Encode video with subtitles from the selected Translation. """
	subtitle_type = Encode.SubtitleType.SOFTSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		return queue_translation_encode(request, pk, self.subtitle_type)


class EncodeQueueTranslationMultiSubView(LoginRequiredMixin, View):
	"""
	Encode video with subtitles from multiple languages.
	Allows user to select which subtitle language to display.
	This feature is only available for English to Foreign translations.
	The user can select which subtitle languages to display in their video player.
	This allows for multiple languages to be bundled into a single video.
	Uses ffmpeg.py: encode_multisub()
	"""
	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		return queue_translation_encode_multisub(request, pk)


# Translations: Subtitles and Dubs - work in progress

class EncodeQueueTranslationHardSubDubView(LoginRequiredMixin, View):
	""" Encode video with captions from the selected Translation. """
	subtitle_type = Encode.SubtitleType.HARDSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		return queue_translation_encode_dub(request, pk, self.subtitle_type)


class EncodeQueueTranslationSoftSubDubView(LoginRequiredMixin, View):
	""" Encode video with subtitles and dubs from the selected Translation. """
	subtitle_type = Encode.SubtitleType.SOFTSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		return queue_translation_encode_dub(request, pk, self.subtitle_type)


class EncodeQueueTranslationMultiSubDubView(LoginRequiredMixin, View):
	""" Encode video with subtitles and dubs from multiple languages and dubs. """
	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		return queue_translation_encode_multisub_dub(request, pk)



###

# class EncodeListView(OwnerListView):
# 	""" List all encodes for a media. """
# 	model = Encode
# 	template_name = 'encodes/encode_list.html'
# 	context_object_name = 'assets'
# 	paginate_by = 10
# 	ordering = ['-created_at']

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qa = qs.select_related('media', 'owner')
# 		return qs

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Encode List'
# 		return context


# class EncodeDetailView(OwnerDetailView):
# 	""" Display encode details. """
# 	model = Encode
# 	template_name = 'encodes/encode_detail.html'
# 	context_object_name = 'asset'

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qa = qs.select_related('media', 'owner')
# 		return qs

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Encode Detail'
# 		return context


class EncodeDeleteView(OwnerDeleteView):
	""" Delete an encode and the associated encode file. """
	model = Encode
	template_name = 'encodes/encode_delete.html'
	context_object_name = 'asset'
	
	def get_success_url(self):
		return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Encode Delete'
		return context


class EncodeTaskStatusJSONView(LoginRequiredMixin, View):
	""" Return encode status as JSON. """
	def get(self, request, pk):
	# For a real app???, you can store progress events in Redis keyed by media id.
	# Change this to use Redis cache instead of database queries!

		try:
			encode = Encode.objects.get(pk=pk, owner=request.user)
		except Encode.DoesNotExist:
			logger.warning(f"EncodeTaskStatusJSONView, encode not found: encode={pk}, user={request.user.id}")
			return JsonResponse({"error": "not found"}, status=404)

		# First, read status and progress from redis cache if available
		# Second, fallback to database if not available
		# encode_cache = caches['celery_tasks_long']
		# cache_key = f"encode_status:{encode_id}:{request.user.id}"
		# encode_status = encode_cache.get(cache_key)
		# if encode_status:
		# 	logger.debug(f"EncodeTaskStatusJSONView, status retrieved from cache: status={encode_status['status']}, media={encode_id}, user={request.user.id}")
		# 	return JsonResponse({'status': encode_status['status'], 'progress': encode_status['progress']})

		# Return lean status
		data = {
			'status': encode.status,
			'progress': encode.progress,
		}
		return JsonResponse(data)

