import os
import re
import json
import uuid
import math
import hashlib
import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.http import JsonResponse, HttpResponseForbidden, HttpResponseBadRequest
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.views.generic import TemplateView, CreateView, ListView, DetailView, UpdateView, DeleteView, FormView
from django.utils.decorators import method_decorator
from django.conf import settings
from django.utils import timezone
from django.core.cache import caches

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView
from custom_auth.owner import OwnerTemplateView, OwnerFormView

from .models import Media
from transcriptions.models import Transcription
from translations.models import Translation
from encodes.models import Encode
from languages.models import Language, Font

from .tasks import process_media_pipeline, update_cache_status

from rest_framework import generics
from rest_framework import filters
from django_filters.rest_framework import DjangoFilterBackend

from files.api.serializers import MediaSerializerList, MediaSerializerDetail
from files.api.serializers import VideoFormatSerializerList, AudioFormatSerializerList

logger = logging.getLogger(__name__)


# Media

class MediaSelectView(LoginRequiredMixin, View):
	""" Upload media portal page. """
	def get(self, request):
		return render(request, "files/media_select.html")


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
	template_name = "files/media_detail.html"
	context_object_name = "asset"
	
	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.prefetch_related("captions")
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Media Detail'
		return context


class MediaUpdateView(OwnerUpdateView):
	model = Media
	template_name = 'files/media_form.html'
	context_object_name = 'asset'
	fields = ['title', 'description', 'original_language']

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Media Update'
		return context


class MediaDeleteView(OwnerDeleteView):
	model = Media
	template_name = 'files/media_confirm_delete.html'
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
		media = request.GET.get("media")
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
			"status": media.status,
			# "progress": 'media_progress',
			"captions": Transcription.objects.filter(media=media_id).exists(),
			"translations": list(Translation.objects.filter(media=media_id).values_list("target_language__code_iso_639_1", flat=True)),
		}

		# Include encodes list for a video
		if media.is_video:
			encodes = Encode.objects.filter(media=media_id, owner=request.user).select_related('target_language')
			encodes_dict = {}
			for encode in encodes:
				encodes_dict[encode.target_language.code_iso_639_1] = {
					"status": encode.status,
					"url": encode.file_name.url if encode.status == Encode.Status.COMPLETE and encode.file_name else None,
				}
			data["encodes"] = encodes_dict
		else:
			data["encodes"] = {}

		logger.debug(f"MediaTaskStatusJSONView, retrieved status: status={media.status}, media={media.id}, user={request.user.id}")
		return JsonResponse(data)


class MediaTriggerProcessView(LoginRequiredMixin, View):
	"""
	Manual trigger to re-run pipeline for media.
	Example: POST /videos/uuid/trigger/
	"""
	def post(self, request, pk):
		try:
			uuid.UUID(pk)
		except (ValueError, TypeError):
			logger.warning(f"MediaTriggerProcessView failed, invalid media parameter, not a valid UUID: user={request.user.id}")
			return JsonResponse({"error": "Invalid Media ID, not a valid UUID"}, status=400)
		
		logger.debug(f"MediaTriggerProcessView POST request received: media={pk}, user={request.user.id}")
		try:
			media = get_object_or_404(Media, pk=pk, owner=request.user)
			logger.debug(f"Media retrieved for processing: media={media.id}, user={request.user.id}")
		except Media.DoesNotExist:
			logger.warning(f"MediaTriggerProcessView failed, media not found: media={pk}, user={request.user.id}")
			return JsonResponse({"error": "not found"}, status=404)

		try:
			process_media_pipeline.delay(str(media.id), media.is_video)
			# let the user select language for translations and encodes later on detail page

			logger.debug(f"MediaTriggerProcessView, triggered media pipeline: media={media.id}, user={request.user.id}")
			return JsonResponse({'status': 'Processing'}, status=202)
		except Exception as e:
			logger.exception(f"Error triggering task pipeline: media={media.id}, user={request.user.id}, error='{e}'")
			return JsonResponse({'status': 'Failed', 'error': 'Failed to trigger media pipeline task'}, status=500)


class MediaListAPI(generics.ListAPIView):
	queryset = Media.objects.all()
	serializer_class = MediaSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'is_video']
	ordering_fields = ['created']
	ordering = ['-created']


# class MediaListAPISearch(generics.ListAPIView):
# 	queryset = Media.objects.all()
# 	serializer_class = MediaSerializerList
# 	filter_backends = [filters.SearchFilter]
# 	search_fields = ['title', 'description']
# 	ordering_fields = ['created']
# 	ordering = ['-created']


class MediaDetailAPI(generics.RetrieveAPIView):
	queryset = Media.objects.all()
	serializer_class = MediaSerializerDetail

