import os
import uuid
import json
import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.http import JsonResponse, HttpResponseForbidden, HttpResponseBadRequest, Http404, HttpResponseRedirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.views import View
from django.views.generic import TemplateView, CreateView, ListView, DetailView, UpdateView, DeleteView, FormView
from django.utils.decorators import method_decorator
from django.conf import settings
from django.utils import timezone
from django.core.cache import caches

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView
from custom_auth.owner import OwnerTemplateView, OwnerFormView, OwnerView

from .models import Encode
from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription
from translations.models import Translation

from files.utils.storage import attachment_download_url

from .forms import EncodeSelectTranscriptionForm, EncodeSelectTranslationForm

from encodes.queues import queue_translation_encode_dub #, queue_translation_encode

logger = logging.getLogger('encodes')



# Transcription: Subtitles only

class EncodeQueueTranscriptionHardSubView(OwnerView):
	""" Encode video with captions from the selected Transcription. """
	subtitle_type = Encode.SubtitleType.HARDSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		from encodes.queues import queue_transcription_encode
		return queue_transcription_encode(request, pk, self.subtitle_type)


class EncodeQueueTranscriptionSoftSubView(OwnerView):
	""" Encode video with subtitles from the selected Transcription. """
	subtitle_type = Encode.SubtitleType.SOFTSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		from encodes.queues import queue_transcription_encode
		return queue_transcription_encode(request, pk, self.subtitle_type)


# Translations: Subtitles only

class EncodeQueueTranslationHardSubView(OwnerView):
	""" Encode HardSubvideo with subtitles from the selected Translation. """
	subtitle_type = Encode.SubtitleType.HARDSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		from encodes.queues import queue_translation_encode
		return queue_translation_encode(request, pk, self.subtitle_type)


class EncodeQueueTranslationSoftSubView(OwnerView):
	""" Encode SoftSub video with subtitles from the selected Translation. """
	subtitle_type = Encode.SubtitleType.SOFTSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		from encodes.queues import queue_translation_encode
		return queue_translation_encode(request, pk, self.subtitle_type)


class EncodeQueueTranslationMultiSubView(OwnerView):
	"""
	Encode MultiSub video with subtitles from multiple languages.
	Allows user to select which subtitle language to display.
	This feature is only available for English to Foreign translations.
	The user can select which subtitle languages to display in their video player.
	This allows for multiple languages to be bundled into a single video.
	Uses ffmpeg.py: encode_multisub()
	"""
	subtitle_type = Encode.SubtitleType.MULTISUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		from encodes.queues import queue_translation_encode
		return queue_translation_encode(request, pk, self.subtitle_type)


# Translations: Subtitles and Dubs

class EncodeQueueTranslationHardSubDubView(OwnerView):
	""" Encode HardSub video with subtitles and dubs from the selected Translation language. """
	subtitle_type = Encode.SubtitleType.HARDSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		# from encodes.queues import queue_translation_encode_dub
		return queue_translation_encode_dub(request, pk, self.subtitle_type)


class EncodeQueueTranslationSoftSubDubView(OwnerView):
	""" Encode SoftSub video with subtitles and dubs from the selected Translation language. """
	subtitle_type = Encode.SubtitleType.SOFTSUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		# from encodes.queues import queue_translation_encode_dub
		return queue_translation_encode_dub(request, pk, self.subtitle_type)


class EncodeQueueTranslationMultiSubDubView(OwnerView):
	""" Encode MultiSub video with subtitles and dubs from multiple Translation languages. """
	subtitle_type = Encode.SubtitleType.MULTISUB

	def get(self, request, pk):
		return redirect('media-detail', pk=pk)

	def post(self, request, pk):
		# from encodes.queues import queue_translation_encode_dub
		return queue_translation_encode_dub(request, pk, self.subtitle_type)


class EncodeDownloadView(LoginRequiredMixin, View):
	"""Redirect to a presigned URL that forces the browser to download the encode file."""
	def get(self, request, *args, **kwargs):
		encode = get_object_or_404(Encode, pk=kwargs['pk'], owner=request.user)
		if not encode.encode_file or not encode.encode_file.name:
			raise Http404
		return HttpResponseRedirect(attachment_download_url(encode.encode_file))


class EncodeTaskStatusJSONView(LoginRequiredMixin, View):
	""" Return encode status as JSON. """
	def get(self, request, *args, **kwargs):
		encode = get_object_or_404(Encode, pk=kwargs['pk'], owner=request.user)
		encode_id = str(encode.id)

		encode_cache = caches['celery_tasks_long']
		cache_key = f"encode_status:{encode_id}:{request.user.id}"
		encode_status = encode_cache.get(cache_key)

		if not encode_status:
			logger.warning(f"EncodeTaskStatusJSONView, status not available: encode={encode_id}, user={request.user.id}")
			return HttpResponseBadRequest('Status not available')

		logger.debug(f"EncodeTaskStatusJSONView, status retrieved from cache: status={encode_status['status']}, encode={encode_id}, user={request.user.id}")
		return JsonResponse({'status': encode_status['status'], 'progress': encode_status['progress']})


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
