import uuid
import logging
import csv

from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.http import HttpResponse, HttpResponseRedirect
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.contrib import messages
from django.conf import settings
from django.utils import timezone
from django.views import View
from django.core.cache import caches

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerUpdateView, OwnerDeleteView
from custom_auth.owner import OwnerTemplateView, OwnerFormView

from .models import Transcription, TranscriptionSegment
from files.models import Media
from languages.models import Language
from dictionaries.models import NoBreakAfter

from .tasks import transcribe_captions_task

from transcriptions.utils.srt_tools import format_ts, escape_vtt_text
from dictionaries.utils import apply_profanity_filter_to_text

from .forms import TranscriptionSelectForm, TranscriptionForm, SegmentForm

from docx import Document

import io
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, FuncFormatter

logger = logging.getLogger('transcriptions')


def seconds_to_hhmmss(x, pos):
	""" Convert seconds to hh:mm:ss format. """
	hours = int(x // 3600)
	minutes = int((x % 3600) // 60)
	seconds = int(x % 60)
	milliseconds = int((x - int(x)) * 1000)
	return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def no_break_after_check(segments_text, language):
	"""
	Replace ". " with ".\r\n" to put each sentence on its own line, except
	where the period belongs to a NoBreakAfter item (e.g. "Mr.", "e.g.").
	Mask each "{item} " with a sentinel containing no ". ", run the global
	replace, then restore. Longest items first so overlapping tokens
	(e.g. "e.g." vs "g.") mask correctly.
	"""
	no_break_after_list = list(NoBreakAfter.objects.filter(language=language).values_list('item', flat=True))
	if no_break_after_list:
		placeholders = {}
		for i, item in enumerate(sorted(no_break_after_list, key=len, reverse=True)):
			placeholder = f"\x00NOBRK{i}\x00"
			placeholders[placeholder] = item
			segments_text = segments_text.replace(f"{item} ", f"{placeholder} ")
			
		segments_text = segments_text.replace(". ", ".\r\n")
		for placeholder, item in placeholders.items():
			segments_text = segments_text.replace(placeholder, item)
		return segments_text
	else:
		return segments_text.replace(". ", ".\r\n")


class TranscriptionConfidenceGraphView(LoginRequiredMixin, View):
	""" Generate transcription confidence graph image. """
	def get(self, request, pk):
		segments = (
			TranscriptionSegment.objects
			.filter(transcription_id=pk)
			.order_by('idx')
			.values_list('start', 'confidence')
		)

		timestamps = [s[0] for s in segments]
		confidence_scores = [s[1] for s in segments]

		plt.figure()
		plt.plot(timestamps, confidence_scores, marker='o')

		plt.title('Transcription Confidence Over Time')
		plt.xlabel('Time (hh:mm:ss)')
		plt.ylabel('Confidence')

		plt.gca().yaxis.set_major_formatter(
			PercentFormatter(xmax=1.0, decimals=1)
		)
		plt.gca().xaxis.set_major_formatter(
			FuncFormatter(seconds_to_hhmmss)
		)
		plt.xticks(rotation=45)

		plt.ylim(0, 1)
		plt.grid(True)
		plt.tight_layout()

		buffer = io.BytesIO()
		plt.savefig(buffer, format='png', bbox_inches='tight')
		plt.close()

		buffer.seek(0)
		return HttpResponse(buffer.getvalue(), content_type='image/png')


class TranscriptionConfidenceView(OwnerDetailView):
	""" Display transcription confidence graph. """
	model = Transcription
	template_name = 'transcriptions/transcription_confidence.html'
	context_object_name = 'transcription'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('media', 'owner', 'original_language')
		qs = qs.prefetch_related('transcription_segments')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		transcription = self.get_object()
		context['confidence_average'] = transcription.confidence_average
		context['page_title'] = 'Transcription Confidence'
		return context


@login_required
def TranscriptionDownload(request, pk):
	""" Download Captions (SRT) """
	transcription = get_object_or_404(Transcription, pk=pk, owner=request.user)
	segments = TranscriptionSegment.objects.filter(transcription=transcription).order_by('idx')
	captions = "\r\n\r\n".join([f"{segment.idx}\r\n{format_ts(segment.start)} --> {format_ts(segment.end)}\r\n{segment.text}" for segment in segments])
	
	captions = apply_profanity_filter_to_text(captions, transcription.original_language, request.user)
	
	response = HttpResponse(captions, content_type='text/plain')
	response['Content-Disposition'] = f'attachment; filename="captions_{transcription.original_language.language_code}.srt"'
	return response


@login_required
def TranscriptionDownloadVTT(request, pk):
	""" Download Captions (VTT) """
	transcription = get_object_or_404(Transcription, pk=pk, owner=request.user)
	segments = TranscriptionSegment.objects.filter(transcription=transcription).order_by('idx')
	cues = [
		f"{format_ts(segment.start)} --> {format_ts(segment.end)}\n{escape_vtt_text(segment.text)}"
		for segment in segments
	]
	captions = "WEBVTT\n\n" + "\n\n".join(cues) + "\n"
	
	captions = apply_profanity_filter_to_text(captions, transcription.original_language, request.user)

	response = HttpResponse(captions, content_type='text/vtt; charset=utf-8')
	response['Content-Disposition'] = f'attachment; filename="captions_{transcription.original_language.language_code}.vtt"'
	return response


@login_required
def TranscriptionDownloadText(request, pk):
	""" Download Captions (TXT) """
	transcription = get_object_or_404(Transcription, pk=pk, owner=request.user)
	segments = TranscriptionSegment.objects.filter(transcription=transcription).order_by('idx')
	segments_text = "\r\n".join([segment.text for segment in segments])
	# arrange the text to have one complete sentence per line
	segments_text = segments_text.replace("\r\n", " ")

	# Check end of sentence character based on language
	if transcription.original_language.language_code == 'ja':
		segments_text = segments_text.replace("。", "。\r\n")
		segments_text = segments_text.replace("？", "？\r\n")
		# segments_text = segments_text.replace("！", "！\r\n")
	else:
		segments_text = segments_text.replace("? ", "?\r\n")
		# segments_text = segments_text.replace("! ", "!\r\n")
		segments_text = no_break_after_check(segments_text, transcription.original_language)

	# Capitalize the first letter of each sentence
	capitalized_lines = []
	for sentence in segments_text.split("\r\n"):
		sentence = sentence.strip()
		if sentence:
			if sentence[0].isalpha() and not sentence[0].isupper():
				sentence = sentence[0].upper() + sentence[1:]
		capitalized_lines.append(sentence)
	segments_text = "\r\n".join(capitalized_lines)

	segments_text = apply_profanity_filter_to_text(segments_text, transcription.original_language.id, request.user.id)

	response = HttpResponse(segments_text, content_type='text/plain')
	response['Content-Disposition'] = f'attachment; filename="captions_{transcription.original_language.language_code}.txt"'
	return response


# @login_required
# def TranscriptionDownloadCSV(request, pk):
# 	""" Download Captions (CSV): one segment per row. """
# 	transcription = get_object_or_404(Transcription, pk=pk, owner=request.user)
# 	segments = TranscriptionSegment.objects.filter(transcription=transcription).order_by('idx')
# 	buffer = io.StringIO()
# 	writer = csv.writer(buffer)
# 	writer.writerow(["index", "start", "end", "text"])
# 	for segment in segments:
# 		writer.writerow([segment.idx, segment.start, segment.end, segment.text])
# 	response = HttpResponse(buffer.getvalue(), content_type='text/csv')
# 	response['Content-Disposition'] = f'attachment; filename="captions_{transcription.original_language.language_code}.csv"'
# 	return response


@login_required
def TranscriptionDownloadWord(request, pk):
	""" Download Captions (Word document): text only, one sentence per line. """
	transcription = get_object_or_404(Transcription, pk=pk, owner=request.user)
	segments = TranscriptionSegment.objects.filter(transcription=transcription).order_by('idx')
	segments_text = "\r\n".join([segment.text or "" for segment in segments])
	segments_text = segments_text.replace("\r\n", " ")
	
	# Check end of sentence character based on language
	if transcription.original_language.language_code == 'ja':
		segments_text = segments_text.replace("。", "。\r\n")
		segments_text = segments_text.replace("？", "？\r\n")
		# segments_text = segments_text.replace("！", "！\r\n")
	else:
		segments_text = segments_text.replace("? ", "?\r\n")
		# segments_text = segments_text.replace("! ", "!\r\n")
		segments_text = no_break_after_check(segments_text, transcription.original_language)

	segments_text = apply_profanity_filter_to_text(segments_text, transcription.original_language.id, request.user.id)

	# Begin Word document
	document = Document()
	for sentence in segments_text.split("\r\n"):
		sentence = sentence.strip()
		if sentence:
			# capitalize the first letter of a sentence
			if sentence[0].isalpha() and not sentence[0].isupper():
				sentence = sentence[0].upper() + sentence[1:]
			document.add_paragraph(sentence)

	buffer = io.BytesIO()
	document.save(buffer)
	buffer.seek(0)
	response = HttpResponse(buffer.getvalue(), content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
	response['Content-Disposition'] = f'attachment; filename="captions_{transcription.original_language.language_code}.docx"'
	return response


class TranscriptionQueueView(LoginRequiredMixin, View):
	""" Manually trigger transcription for a media from the UI. """
	def get(self, request, pk):
		media = get_object_or_404(Media, pk=pk, owner=request.user)

		transcribe_captions_task.delay(media.id, request.user.id)
		
		logger.debug(f"TranscriptionQueueView, transcribe task queued: task=transcribe_captions_task, media={media.id}, language={media.original_language.language_code}, user={request.user.id}")
		return redirect('media-detail', pk=media.id)


class TranscriptionTaskStatusJSONView(LoginRequiredMixin, View):
	""" Return transcription status as JSON. """
	def get(self, request, pk):
		try:
			transcription = Transcription.objects.get(pk=pk, owner=request.user)
		except Transcription.DoesNotExist:
			logger.warning(f"TranscriptionTaskStatusJSONView, transcription not found: transcription={pk}, user={request.user.id}")
			return JsonResponse({"error": "not found"}, status=404)

		data = {
			'status': transcription.status,
			'progress': transcription.progress,
		}
		return JsonResponse(data)


class TranscriptionListView(OwnerListView):
	""" List all transcriptions for a media. """
	model = Transcription
	template_name = 'transcriptions/transcription_list.html'
	context_object_name = 'transcriptions'
	ordering = ['-created_at']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('media', 'owner')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions'
		return context


class TranscriptionDetailView(OwnerDetailView):
	""" Display transcription by segments in SRT format. """
	model = Transcription
	template_name = 'transcriptions/transcription_detail.html'
	context_object_name = 'transcription'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('media', 'owner', 'original_language')
		qs = qs.prefetch_related('transcription_segments')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions SRT'
		return context


class TranscriptionTextDetailView(OwnerDetailView):
	""" Display transcription by segments in text format. """
	model = Transcription
	template_name = 'transcriptions/transcription_detail_text.html'
	context_object_name = 'transcription'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('media', 'owner', 'original_language')
		qs = qs.prefetch_related('transcription_segments')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions Text'
		return context


class TranscriptionUpdateView(OwnerUpdateView):
	""" Update a transcription. """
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


# class TranscriptionDeleteView(OwnerDeleteView):
# 	model = Transcription
# 	template_name = 'transcriptions/transcription_delete.html'
# 	context_object_name = 'transcription'

# 	def get_success_url(self):
# 		return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Captions Delete'
# 		return context


# class SegmentListView(OwnerListView):
# 	model = TranscriptionSegment
# 	template_name = 'transcriptions/transcription_segment_list.html'
# 	context_object_name = 'segments'
# 	ordering = ['transcription__media__title', 'idx']

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related("transcription", "transcription__media", "transcription__owner")
# 		return qs

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Segments List'
# 		return context


# class SegmentDetailView(OwnerDetailView):
# 	model = TranscriptionSegment
# 	template_name = 'transcriptions/transcription_segment_detail.html'
# 	context_object_name = 'segment'

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related("transcription", "transcription__media", "transcription__owner")
# 		return qs

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Segment Detail'
# 		return context


# class SegmentUpdateView(OwnerUpdateView):
# 	model = TranscriptionSegment
# 	form_class = SegmentForm
# 	template_name = 'transcriptions/transcription_segment_form.html'
# 	context_object_name = 'segment'

# 	def get_success_url(self):
# 		return reverse_lazy('transcription-detail', kwargs={'pk': self.object.transcription.pk})

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related("transcription", "transcription__media", "transcription__owner")
# 		return qs

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Segment Update'
# 		context['transcription'] = self.object.transcription
# 		return context


# class SegmentDeleteView(OwnerDeleteView):
# 	model = TranscriptionSegment
# 	template_name = 'transcriptions/transcription_segment_delete.html'
# 	context_object_name = 'segment'

# 	def get_success_url(self):
# 		return reverse_lazy('transcription-detail', kwargs={'pk': self.object.transcription.pk})

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Segment Delete'
# 		return context
