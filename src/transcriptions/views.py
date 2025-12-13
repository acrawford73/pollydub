import uuid
import logging

from django.shortcuts import render, get_object_or_404
from django.urls import reverse_lazy
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib.auth.decorators import login_required

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerUpdateView, OwnerDeleteView

from .models import Transcription, Segments
from files.models import Media
from languages.models import Language

from .forms import TranscriptionForm
from .utils import srt_tools

logger = logging.getLogger(__name__)


@login_required
def TranscriptionDownload(request, pk):
	""" Download Captions (SRT) """
	segments = Segment.objects.filter(transcription=pk)
	# combine idx, start, end, text into a single string
	captions = "\r\n\r\n".join([f"{segment.idx}\r\n{segment.start} --> {segment.end}\r\n{segment.text}" for segment in segments])
	response = HttpResponse(captions, content_type='text/plain')
	response['Content-Disposition'] = f'attachment; filename="captions_{segments.transcription.original_language}.srt"'
	return response


@login_required
def TranscriptionDownloadText(request, pk):
	""" Download Captions (TXT) """
	segments = Segment.objects.filter(transcription=pk)
	# combine just the text from each segment
	segments_text = "\n\n".join([segment.text for segment in segments])
	response = HttpResponse(segments_text, content_type='text/plain')
	response['Content-Disposition'] = f'attachment; filename="captions_{segments.transcription.original_language}.txt"'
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


class TranscriptionUpdateView(OwnerUpdateView):
	model = Transcription
	form_class = TranscriptionForm
	template_name = 'transcriptions/transcription_form.html'
	context_object_name = 'transcription'

	def get_success_url(self):
		return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})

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
