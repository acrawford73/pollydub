import uuid
import logging

from django.shortcuts import render, get_object_or_404
from django.urls import reverse_lazy
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerUpdateView, OwnerDeleteView

from .models import Transcription
from files.models import Media
from languages.models import Language

from .forms import TranscriptionForm
from .utils import srt_tools

logger = logging.getLogger(__name__)


@login_required
def CaptionsDownload(request, pk):
	""" Download Captions (SRT) """
	transcription = get_object_or_404(Transcription, pk=pk, owner=request.user)
	captions = transcription.srt_text or "empty"
	response = HttpResponse(captions, content_type='text/plain')
	response['Content-Disposition'] = f'attachment; filename="captions_{transcription.original_language}.srt"'
	return response


@login_required
def CaptionsDownloadRaw(request, pk):
	""" Download Captions (SRT) """
	transcription = get_object_or_404(Transcription, pk=pk, owner=request.user)
	captions = transcription.srt_text_raw or "empty"
	response = HttpResponse(captions, content_type='text/plain')
	response['Content-Disposition'] = f'attachment; filename="captions_{transcription.original_language}.srt"'
	return response


class TranscriptionListView(OwnerListView):
	model = Transcription
	template_name = 'transcriptions/transcription_list.html'
	context_object_name = 'transcriptions'
	ordering = ['-created_at']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related()
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions'
		return context


class TranscriptionDetailView(OwnerDetailView):
	model = Transcription
	template_name = 'transcriptions/transcription_detail.html'
	context_object_name = 'transcription'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related("media", "owner")
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions Detail'
		return context


class TranscriptionDetailRawView(OwnerDetailView):
	model = Transcription
	template_name = 'transcriptions/transcription_detail_raw.html'
	context_object_name = 'transcription'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related("media", "owner")
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions Detail'
		return context


class TranscriptionUpdateView(OwnerUpdateView):
	model = Transcription
	form_class = TranscriptionForm
	template_name = 'transcriptions/transcription_form.html'
	context_object_name = 'transcription'
	
	def get_success_url(self):
		return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})

	def form_valid(self, form):
		"""Rebuild srt_text_raw from srt_text when updating."""
		# Get the updated srt_text from the form
		srt_text = form.cleaned_data.get('srt_text', '')
		if srt_text:
			# Rebuild srt_text_raw from the updated srt_text
			form.instance.srt_text_raw = srt_tools.build_srt_raw(srt_text)
		return super().form_valid(form)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions Update'
		return context


class TranscriptionDeleteView(OwnerDeleteView):
	model = Transcription
	template_name = 'transcriptions/transcription_confirm_delete.html'
	context_object_name = 'transcription'

	def get_success_url(self):
		return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions Delete'
		return context
