import uuid
import logging

from django.shortcuts import render, get_object_or_404
from django.urls import reverse_lazy
from django.http import HttpResponse, HttpResponseRedirect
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

	def form_valid(self, form):
		"""
		Save the form as usual, then ensure srt_text_raw contains
		the caption text with SRT formatting removed.
		"""
		# # Let the base class save the form and set self.object
		# response = super().form_valid(form)

		# # Use the object's srt_text and convert to raw plain text
		# raw = ""
		# srt_text = (self.object.srt_text or "").strip()
		# if srt_text:
		# 	raw = srt_tools.build_srt_raw(srt_text)

		# # Persist only the srt_text_raw field to avoid altering other fields
		# self.object.srt_text_raw = raw
		# self.object.save(update_fields=['srt_text_raw'])
		# return response

		obj = form.save(commit=False)

		srt_text = (obj.srt_text or "").strip()
		raw = ""
		if srt_text:
			raw = srt_tools.build_srt_raw(srt_text)

		obj.save()
		self.object = obj
		return HttpResponseRedirect(self.get_success_url())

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
