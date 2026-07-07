import os
import re
import json
import uuid
import math
import hashlib
import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.http import JsonResponse, HttpResponseForbidden, HttpResponseBadRequest, Http404, HttpResponseRedirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.views import View
from django.views.generic import TemplateView, CreateView, ListView, DetailView, UpdateView, DeleteView, FormView
from django.utils.decorators import method_decorator
from django.conf import settings
from django.utils import timezone
from django.core.cache import caches
from django.db.models import Count, Prefetch, Q

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView
from custom_auth.owner import OwnerTemplateView, OwnerFormView

from .models import Media
from transcriptions.models import Transcription
from translations.models import Translation
from dubs.models import Dub
from encodes.models import Encode, EncodeMultiSubLanguage
from languages.models import Language
from ollamaai.models import Summary, Keyword

from transcriptions.tasks import transcribe_captions_task

from .tasks import update_cache_status

from .forms import MediaForm
from dubs.forms import DubSelectTranslationForm
from encodes.forms import EncodeSelectTranslationForm, EncodeSelectTranslationDubForm
from .utils.storage import attachment_download_url

logger = logging.getLogger('files')


# Media

class MediaSelectView(LoginRequiredMixin, View):
	""" Upload media portal page. """
	def get(self, request):
		return render(request, 'files/media_select.html')


class MediaListView(OwnerListView):
	model = Media
	template_name = 'files/media_list.html'
	context_object_name = 'assets'
	paginate_by = 20
	ordering = ['-created']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related()
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Media'
		return context


class MediaDetailView(OwnerDetailView):
	model = Media
	template_name = 'files/media_detail.html'
	context_object_name = 'asset'
	
	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('original_language')
		qs = qs.prefetch_related(
			Prefetch(
				'captions',
				queryset=Transcription.objects.select_related('original_language').prefetch_related(
					Prefetch(
						'ollama_summaries',
						queryset=Summary.objects.prefetch_related(
							Prefetch('keywords', queryset=Keyword.objects.order_by('keyword'))
						).order_by('-created_at'),
					)
				).order_by('-created_at')
			),
			Prefetch('translations', queryset=Translation.objects.select_related('target_language').order_by('-created_at')),
			Prefetch('dubs', queryset=Dub.objects.select_related('target_language', 'voice').order_by('-created_at')),
			Prefetch('encodes',
				queryset=Encode.objects.select_related('target_language').prefetch_related(
					Prefetch(
						'encode_multisub_languages',
						queryset=EncodeMultiSubLanguage.objects.select_related('target_language').order_by('target_language__language_name'),
					)
				).order_by('-created_at')
			)
		)
		qs = qs.annotate(
			transcriptions_count=Count('captions', distinct=True),
			translations_count=Count('translations', distinct=True),
			dubs_count=Count('dubs', distinct=True),
			encodes_count=Count('encodes', distinct=True)
		)
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Media Detail'
		
		# pulled from the prefetch data above, for all tabs
		context['captions'] = self.object.captions.all()
		context['translations'] = self.object.translations.all()
		context['dubs'] = self.object.dubs.all()
		context['encodes'] = self.object.encodes.all()
		# context['ollama_summaries'] = self.object.captions.all().prefetch_related(
		# 	Prefetch('ollama_summaries', queryset=Summary.objects.order_by('-created_at'))
		# )

		# Language selection forms
		context['dub_form'] = DubSelectTranslationForm(media=self.object)
		context['encode_translation_form'] = EncodeSelectTranslationForm(media=self.object)
		context['encode_dub_translation_form'] = EncodeSelectTranslationDubForm(media=self.object)
		return context


class MediaUpdateView(OwnerUpdateView):
	model = Media
	form_class = MediaForm
	template_name = 'files/media_form.html'
	context_object_name = 'asset'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Media Update'
		return context


class MediaDeleteView(OwnerDeleteView):
	model = Media
	template_name = 'files/media_delete.html'
	context_object_name = 'asset'
	success_url = reverse_lazy('media-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Media Delete'
		return context


class MediaTaskStatusJSONView(LoginRequiredMixin, View):
	def get(self, request, *args, **kwargs):
		# Store progress events in Redis keyed by video id.
		# Change this to use Redis cache instead of database queries
		
		# Check if media parameter was received
		media = request.GET.get('media')
		if not media:
			logger.warning(f"MediaTaskStatusJSONView, missing media parameter: user={request.user.id}")
			return JsonResponse({"error": "missing video"}, status=400)
		
		try:
			uuid.UUID(media)
		except (ValueError, TypeError):
			logger.warning(f"MediaTaskStatusJSONView, invalid media parameter, not a valid UUID: user={request.user.id}")
			return JsonResponse({"error": "Invalid Media ID, not a valid UUID"}, status=400)
		
		media_id = str(media)

		# First, read status and progress from redis cache if available, fallback to database if not available
		# media_cache = caches['media_status']
		# cache_key = f"media_status:{media_id}:{request.user.id}"
		# media_cache_result = media_cache.get(cache_key)

		# if media_cache_result:
		# 	media_status = media_cache_result['status']
		# 	media_progress = media_cache_result['progress']
		# 	logger.debug(f"MediaTaskStatusJSONView, status retrieved from cache: status={media_status}, progress={media_progress}%, media={media_id}, user={request.user.id}")
		# 	return JsonResponse({"status": media_status, "progress": media_progress})

		# Fallback to database query
		try:
			media = Media.objects.get(pk=media_id, owner=request.user)
		except Media.DoesNotExist:
			logger.warning(f"MediaTaskStatusJSONView, media not found: media={media_id}, user={request.user.id}")
			return JsonResponse({"error": "not found"}, status=404)

		# Return lean status
		data = {
			'status': media.status,
			# "progress": 'media_progress',
			'captions': Transcription.objects.filter(media=media_id, owner=request.user).exists(),
			'translations': list(Translation.objects.filter(media=media_id, owner=request.user).values_list('target_language__language_code', flat=True)),
			'dubs': list(Dub.objects.filter(media=media_id, owner=request.user).values_list('target_language__language_code', flat=True)),
		}

		# Include encodes list only for videos
		encodes_list = None
		data['encodes'] = []
		if media.media_type == Media.MediaType.VIDEO:
			encodes_list = list(Encode.objects.filter(media=media_id, owner=request.user).values_list('target_language__language_code', flat=True))
			if encodes_list is not None:
				data['encodes'] = encodes_list

		logger.debug(f"MediaTaskStatusJSONView, retrieved status: status={media.status}, media={media.id}, user={request.user.id}")
		return JsonResponse(data)


# this needs to be moved to transcriptions/views.py
class MediaTriggerProcessView(LoginRequiredMixin, View):
	"""
	Manual trigger to re-run pipeline for media.
	Example: POST /media/uuid/trigger/
	"""
	def post(self, request, pk):
		logger.debug(f"MediaTriggerProcessView POST request received: media={pk}, user={request.user.id}")
		try:
			media = get_object_or_404(Media, pk=pk, owner=request.user)
			media_id = media.id
			user_id = media.owner.id
			logger.debug(f"Media retrieved for processing: media={media.id}, user={request.user.id}")
		except Media.DoesNotExist:
			logger.warning(f"MediaTriggerProcessView failed, media not found: media={pk}, user={request.user.id}")
			media.status = Media.Status.FAILED
			media.last_error = "Media not found"
			media.save(update_fields=["status", "last_error"])
			return JsonResponse({"error": "not found"}, status=404)

		try:
			# Kick off a manual transcribe
			transcribe_captions_task.delay(media_id, user_id)

			#process_media_pipeline.delay(str(media.id), media.media_type)
			# let the user select language for translations and encodes later on detail page

			logger.debug(f"MediaTriggerProcessView, triggered transcription task: media={media_id}, user={user_id}")
			return JsonResponse({'status': 'Processing'}, status=202)
		except Exception as e:
			media.status = Media.Status.FAILED
			media.last_error = str(e)
			media.save(update_fields=["status", "last_error"])
			logger.exception(f"Error triggering transcription task: media={media.id}, user={request.user.id}, error='{e}'")
			return JsonResponse({'status': 'Failed', 'error': 'Failed to trigger media pipeline task'}, status=500)


@login_required
def MediaDownloadView(request, pk):
	"""Redirect to a presigned URL that forces the browser to download the original media file."""
	media = get_object_or_404(Media, pk=pk, owner=request.user)
	if not media.media_file or not media.media_file.name:
		raise Http404

	return HttpResponseRedirect(attachment_download_url(media.media_file))
