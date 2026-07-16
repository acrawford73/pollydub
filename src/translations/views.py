import uuid
import logging
import csv

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.views.generic import CreateView, ListView, DetailView, UpdateView, DeleteView, FormView
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.urls import reverse_lazy

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView
from custom_auth.owner import OwnerTemplateView, OwnerFormView

from .models import Translation, TranslationSegment
from languages.models import Language
from files.models import Media
from transcriptions.models import Transcription, TranscriptionSegment

from transcriptions.utils.srt_tools import format_ts, escape_vtt_text, no_break_after_check
from dictionaries.utils import apply_profanity_filter_to_text

from .forms import TranslationSelectForm, TranslationForm, SegmentForm, TranslationTextForm

import io

logger = logging.getLogger('translations')



def seconds_to_hhmmss(x, pos):
	""" Convert seconds to hh:mm:ss format. """
	hours = int(x // 3600)
	minutes = int((x % 3600) // 60)
	seconds = int(x % 60)
	milliseconds = int((x - int(x)) * 1000)
	return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


class TranslationConfidenceGraphView(LoginRequiredMixin, View):
	""" Generate translation confidence graph image. """
	def get(self, request, pk):
		import matplotlib
		matplotlib.use('Agg')
		import matplotlib.pyplot as plt
		from matplotlib.ticker import PercentFormatter, FuncFormatter

		segments = (
			TranslationSegment.objects
			.filter(translation_id=pk)
			.order_by('idx')
			.values_list('start', 'confidence')
		)

		timestamps = [s[0] for s in segments]
		confidence_scores = [s[1] for s in segments]

		plt.figure()
		plt.plot(timestamps, confidence_scores, marker='o')

		plt.title('Translation Confidence Over Time')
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


class TranslationConfidenceView(OwnerDetailView):
	""" Display translation confidence graph. """
	model = Translation
	template_name = 'translations/translation_confidence.html'
	context_object_name = 'translation'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('media', 'owner', 'target_language')
		qs = qs.prefetch_related('translation_segments')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		translation = self.get_object()
		context['confidence_average'] = translation.confidence_average
		context['page_title'] = 'Translation Confidence'
		return context


@login_required
def TranslationDownloadSRT(request, pk):
	""" Download Captions (SRT) """
	translation = get_object_or_404(Translation, pk=pk, owner=request.user)
	segments = TranslationSegment.objects.filter(translation=translation).order_by('idx')
	captions = "\r\n\r\n".join([f"{segment.idx}\r\n{format_ts(segment.start)} --> {format_ts(segment.end)}\r\n{segment.text}" for segment in segments])
	
	# TODO: Site and User dictionary replacements
	
	captions = apply_profanity_filter_to_text(captions, translation.target_language, request.user)

	response = HttpResponse(captions, content_type='text/plain')
	response['Content-Disposition'] = f'attachment; filename="subtitles_{translation.target_language.language_code}.srt"'
	return response


@login_required
def TranslationDownloadVTT(request, pk):
	""" Download Captions (VTT) """
	translation = get_object_or_404(Translation, pk=pk, owner=request.user)
	segments = TranslationSegment.objects.filter(translation=translation).order_by('idx')
	cues = [
		f"{format_ts(segment.start)} --> {format_ts(segment.end)}\n{escape_vtt_text(segment.text)}"
		for segment in segments
	]
	captions = "WEBVTT\n\n" + "\n\n".join(cues) + "\n"
	
	captions = apply_profanity_filter_to_text(captions, translation.target_language, request.user)

	response = HttpResponse(captions, content_type='text/vtt; charset=utf-8')
	response['Content-Disposition'] = f'attachment; filename="subtitles_{translation.target_language.language_code}.vtt"'
	return response


@login_required
def TranslationDownloadText(request, pk):
	""" Download Captions (TXT) """
	translation = get_object_or_404(Translation, pk=pk, owner=request.user)
	# TODO change this to translation=translation
	segments = TranslationSegment.objects.filter(translation=translation).order_by('idx')
	segments_text = "\r\n".join([segment.text for segment in segments])
	# arrange the text to have one complete sentence per line
	segments_text = segments_text.replace("\r\n", " ")

	# Check end of sentence character based on language
	if translation.target_language.language_code == 'ja':
		segments_text = segments_text.replace("。", "。\r\n")
		segments_text = segments_text.replace("？", "？\r\n")
		# segments_text = segments_text.replace("！", "！\r\n")
	else:
		segments_text = segments_text.replace("? ", "?\r\n")
		# segments_text = segments_text.replace("! ", "!\r\n")
		segments_text = no_break_after_check(segments_text, translation.target_language)

	# make the first letter of a sentence is capitalized
	capitalized_lines = []
	for sentence in segments_text.split("\r\n"):
		sentence = sentence.strip()
		if sentence:
			if sentence[0].isalpha() and not sentence[0].isupper():
				sentence = sentence[0].upper() + sentence[1:]
		capitalized_lines.append(sentence)
	segments_text = "\r\n".join(capitalized_lines)

	segments_text = apply_profanity_filter_to_text(segments_text, translation.target_language, request.user)

	response = HttpResponse(segments_text, content_type='text/plain')
	response['Content-Disposition'] = f'attachment; filename="translation_{translation.target_language.language_code}.txt"'
	return response


@login_required
def TranslationDownloadCSV(request, pk):
	""" Download Captions (CSV): one segment per row. """
	translation = get_object_or_404(Translation, pk=pk, owner=request.user)
	segments = TranslationSegment.objects.filter(translation=translation).order_by('idx')
	buffer = io.StringIO()
	writer = csv.writer(buffer)
	writer.writerow(["index", "start", "end", "text"])
	for segment in segments:
		writer.writerow([segment.idx, segment.start, segment.end, segment.text])
	response = HttpResponse(buffer.getvalue(), content_type='text/csv')
	response['Content-Disposition'] = f'attachment; filename="translation_{translation.target_language.language_code}.csv"'
	return response


@login_required
def TranslationDownloadWord(request, pk):
	""" Download Captions (Word document): text only, one sentence per line. """
	translation = get_object_or_404(Translation, pk=pk, owner=request.user)
	segments = TranslationSegment.objects.filter(translation=translation).order_by('idx')
	segments_text = "\r\n".join([segment.text or "" for segment in segments])
	segments_text = segments_text.replace("\r\n", " ")

	# Check end of sentence character based on language
	if translation.target_language.language_code == 'ja':
		segments_text = segments_text.replace("。", "。\r\n")
		segments_text = segments_text.replace("？", "？\r\n")
		# segments_text = segments_text.replace("！", "！\r\n")
	else:
		segments_text = segments_text.replace("? ", "?\r\n")
		# segments_text = segments_text.replace("! ", "!\r\n")
		segments_text = no_break_after_check(segments_text, translation.target_language)

	segments_text = apply_profanity_filter_to_text(segments_text, translation.target_language, request.user)

	# Begin Word document
	from docx import Document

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
	response['Content-Disposition'] = f'attachment; filename="translation_{translation.target_language.language_code}.docx"'
	return response


class TranslationQueueView(OwnerFormView):
	"""
	ENGLISH --> FOREIGN
	Queue translation task for foreign language translation.
	Form used to select the target language.
	Example: GET /translation/<uuid:pk>/queue/
	"""
	model = Media
	template_name = 'translations/translation_form.html'
	form_class = TranslationSelectForm
	context_object_name = 'media'

	# must check if transcription is already completed for media

	def dispatch(self, request, *args, **kwargs):
		self.media = get_object_or_404(Media, pk=kwargs["pk"], owner=request.user)
		# Get transcription for the media's original language
		# transcription = self.media.captions.filter(original_language=self.media.original_language.id).first()
		# if not transcription or transcription.status != Transcription.Status.COMPLETE:
		# 	# if transcription is not complete, show error message
		# 	messages.error(request, "Transcription hasn't been completed yet.")
		# 	return redirect('media-detail', pk=self.media.id)
		return super().dispatch(request, *args, **kwargs)

	def form_valid(self, form):
		lang = form.cleaned_data['language']
		from .tasks import translate_captions_task_foreign
		
		translate_captions_task_foreign.delay(self.media.id, self.request.user.id, lang.id, lang.language_code)

		logger.debug(f"TranslateQueueView, translation task queued: media={self.media.id}, from language={self.media.original_language.language_code.upper()}, to language={lang.language_code.upper()}, user={self.request.user.id}")
		return redirect('media-detail', pk=self.media.id)

	def get_context_data(self, **kwargs):
		ctx = super().get_context_data(**kwargs)
		ctx['page_title'] = 'Translation - Select Target Language'
		ctx['media'] = self.media
		return ctx


class TranslationQueueEnglishView(LoginRequiredMixin, View):
	"""
	FOREIGN --> ENGLISH
	Queue translation task for English only.
	No form needed - automatically uses English language.
	Example: GET /translation/<uuid:pk>/queue/english/
	"""
	def get(self, request, pk):
		media = get_object_or_404(Media, pk=pk, owner=request.user)
		english_lang = get_object_or_404(Language, language_code='en')
		from .tasks import translate_captions_task
		
		translate_captions_task.delay(media.id, request.user.id, english_lang.id, english_lang.language_code)
		
		logger.debug(f"TranslationQueueEnglishView, translation task queued: media={media.id}, to language=EN, user={request.user.id}")
		return redirect('media-detail', pk=media.id)


class TranslationQueueRetranslateView(LoginRequiredMixin, View):
	"""
	ENGLISH --> FOREIGN
	Re-queue translation for the same target language as an existing translation.
	Example: GET /translation/retranslate/<uuid:pk>/
	"""
	def get(self, request, pk):
		translation = get_object_or_404(Translation, pk=pk, owner=request.user)
		media = translation.media
		lang = translation.target_language
		from .tasks import translate_captions_task_foreign

		translate_captions_task_foreign.delay(media.id, request.user.id, lang.id, lang.language_code)

		logger.debug(f"TranslationQueueRetranslateView, translation task queued: media={media.id}, to language={lang.language_code.upper()}, user={request.user.id}")
		return redirect('media-detail', pk=media.id)


class TranslationTaskStatusJSONView(LoginRequiredMixin, View):
	""" Return translation status as JSON for polling. """
	def get(self, request, pk):
		try:
			translation = Translation.objects.get(pk=pk, owner=request.user)
		except Translation.DoesNotExist:
			logger.warning(f"TranslationTaskStatusJSONView, translation not found: translation={pk}, user={request.user.id}")
			return JsonResponse({"error": "not found"}, status=404)

		data = {
			'status': translation.status,
			'progress': translation.progress,
		}
		return JsonResponse(data)


class TranslationTextView(OwnerFormView):
	""" Translate text from one language to another through the UI form. """
	model = Translation
	template_name = 'translations/translation_text.html'
	form_class = TranslationTextForm
	context_object_name = 'translation'
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Translate Text'
		context['translated_text'] = kwargs.get('translated_text', '')
		return context

	def form_valid(self, form):
		original_language = form.cleaned_data['original_language']
		target_language = form.cleaned_data['target_language']
		text = form.cleaned_data['text']
		try:
			from .tasks import translate_text_task

			result = translate_text_task.delay(self.request.user.id, text, original_language.id, target_language.id)
			translated_text = result.get(timeout=60)
			if translated_text is None or translated_text == "":
				logger.error(f"Translation text is missing or unknown: task=translate_text_task, original_language={original_language.language_code}, target_language={target_language.language_code}, user={self.request.user.id}")
				messages.warning(self.request, "Translation for that phrase is unknown.")
				return self.form_invalid(form)
		except Exception:
			logger.error(f"Translation failed: task=translate_text_task, text={text}, original_language={original_language.language_code}, target_language={target_language.language_code}, user={self.request.user.id}")
			messages.error(self.request, "Translation failed. Please try again.")
			return self.form_invalid(form)
		context = self.get_context_data(form=form, translated_text=translated_text)
		return self.render_to_response(context)


class TranslationListView(OwnerListView):
	""" List all translations for a media. """
	model = Translation
	template_name = 'translations/translation_list.html'
	context_object_name = 'translations'
	ordering = ['-created_at']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('media', 'owner')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Translations'
		return context


class TranslationSRTDetailView(OwnerDetailView):
	model = Translation
	template_name = 'translations/translation_detail.html'
	context_object_name = 'translation'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('media', 'owner', 'target_language')
		qs = qs.prefetch_related('translation_segments')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions SRT'
		return context


class TranslationVTTDetailView(OwnerDetailView):
	model = Translation
	template_name = 'translations/translation_detail.html'
	context_object_name = 'translation'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('media', 'owner', 'target_language')
		qs = qs.prefetch_related('translation_segments')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions VTT'
		return context


class TranslationTextDetailView(OwnerDetailView):
	model = Translation
	template_name = 'translations/translation_detail_text.html'
	context_object_name = 'translation'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('media', 'owner', 'target_language')
		qs = qs.prefetch_related('translation_segments')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Captions Text'
		return context


class TranslationUpdateView(OwnerUpdateView):
	model = Translation
	form_class = TranslationForm
	template_name = 'translations/translation_form.html'
	context_object_name = 'translation'
	
	def get_success_url(self):
		return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Translation Update'
		return context


class TranslationDeleteView(OwnerDeleteView):
	model = Translation
	template_name = 'translations/translation_delete.html'
	context_object_name = 'translation'

	def get_success_url(self):
		return reverse_lazy('media-detail', kwargs={'pk': self.object.media.pk})

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Translation Delete'
		return context


# class SegmentListView(OwnerListView):
# 	model = TranslationSegment
# 	template_name = 'translations/segment_list.html'
# 	context_object_name = 'segments'
# 	ordering = ['translation__media__title', 'idx']

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related('translation', 'translation__media', 'translation__owner')
# 		return qs

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Segments List'
# 		return context


# class SegmentDetailView(OwnerDetailView):
# 	model = TranslationSegment
# 	template_name = 'translations/translation_segment_detail.html'
# 	context_object_name = 'segment'

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related('translation', 'translation__media', 'translation__owner')
# 		return qs

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Segment Detail'
# 		return context


# class SegmentUpdateView(OwnerUpdateView):
# 	model = TranslationSegment
# 	form_class = SegmentForm
# 	template_name = 'translations/segment_form.html'
# 	context_object_name = 'segment'

# 	def get_success_url(self):
# 		return reverse_lazy('translation-detail-srt', kwargs={'pk': self.object.translation.pk})

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related('translation', 'translation__media', 'translation__owner')
# 		return qs

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Segment Update'
# 		return context


# class SegmentDeleteView(OwnerDeleteView):
# 	model = TranslationSegment
# 	template_name = 'translations/segment_delete.html'
# 	context_object_name = 'segment'

# 	def get_success_url(self):
# 		return reverse_lazy('translation-detail-srt', kwargs={'pk': self.object.translation.pk})

# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Segment Delete'
# 		return context
