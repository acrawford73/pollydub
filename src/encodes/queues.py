import logging

from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages

from celery import chain

from dubs.models import Dub
from encodes.models import Encode
from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription
from translations.models import Translation

from encodes.forms import EncodeSelectTranscriptionForm, EncodeSelectTranslationForm, EncodeSelectTranslationDubForm
from encodes.forms import dub_missing_message

from files.tasks import extract_audio_dub_task
from dubs.tasks import prep_dub_audio_voiceover_task, prep_dub_audio_task
from encodes.tasks import encode_caption_task, encode_caption_dub_task, calculate_checksum_task

logger = logging.getLogger('encodes')


# ------------------------------------------------------------------------------------------------
# This file contains helpers for view.py, and is used to queue encode tasks.
# TC and TL queues have to be separate because translations use a form to select the target language.
# ------------------------------------------------------------------------------------------------


def redirect_encode_form_errors(request, media, form):
	""" Redirect to the encode form with error messages. """
	for error in form.non_field_errors():
		messages.error(request, error)
	for errors in form.errors.values():
		for error in errors:
			messages.error(request, error)
	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')


# Transcription: Subtitles Only

def queue_transcription_encode(request, pk, subtitle_type):
	""" Queue a transcription encode task. """
	media = get_object_or_404(Media, pk=pk, owner=request.user)

	if media.status != Media.Status.READY and media.status != Media.Status.FAILED:
		messages.error(request, 'The selected media is not ready. Please wait for the encoding to finish.')
		return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	stt_type = Encode.SttType.TRANSCRIPTION

	chain(
		encode_caption_task.s(media.id, stt_type, subtitle_type), 
		calculate_checksum_task.s()
	).apply_async()

	logger.debug(f"EncodeQueueTranscriptionView, encode task queued: subtitle_type={subtitle_type}, media={media.id}, user={request.user.id}")
	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')


# Translations: Subtitles Only

def queue_translation_encode(request, pk, subtitle_type):
	""" Validate language selection and queue a translation encode task. """
	media = get_object_or_404(Media, pk=pk, owner=request.user)

	if media.status != Media.Status.READY and media.status != Media.Status.FAILED:
		messages.error(request, 'The selected media is not ready. Please wait for the encoding to finish.')
		return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	if subtitle_type == Encode.SubtitleType.MULTISUB:
		multisub_min_message = 'Please select at least two languages or more for a MultiSub.'
		if len(request.POST.getlist('language')) < 2:
			messages.error(request, multisub_min_message)
			return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	form = EncodeSelectTranslationForm(request.POST, media=media)
	if not form.is_valid():
		return redirect_encode_form_errors(request, media, form)

	stt_type = Encode.SttType.TRANSLATION
	if subtitle_type == Encode.SubtitleType.HARDSUB:
		stype = 'Hard'
	elif subtitle_type == Encode.SubtitleType.SOFTSUB:
		stype = 'Soft'
	elif subtitle_type == Encode.SubtitleType.MULTISUB:
		stype = 'Multi'

	languages = form.cleaned_data['language']
	language_names = ', '.join(str(lang) for lang in languages)

	if subtitle_type == Encode.SubtitleType.MULTISUB:
		if len(languages) < 2:
			messages.error(request, multisub_min_message)
			return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')
		language_ids = [lang.id for lang in languages]	

		chain(
			encode_caption_task.s(media.id, stt_type, subtitle_type, language_ids), 
			calculate_checksum_task.s(),
		).apply_async()

		logger.debug(f"EncodeQueueTranslation{stype}SubView, encode task queued: subtitle_type={subtitle_type}, target_language={language_names}, media={media.id}, user={request.user.id}")
		messages.success(request, f'Queued {stype}Sub encode for {len(languages)} languages, {language_names}.')

	# User can select more than one language for HARDSUB & SOFTSUB, each encode by language will be queued.
	# if subtitle_type == Encode.SubtitleType.HARDSUB or subtitle_type == Encode.SubtitleType.SOFTSUB:
	else:
		queued = 0
		for lang in languages:

			chain(
				encode_caption_task.s(media.id, stt_type, subtitle_type, [lang.id]), 
				calculate_checksum_task.s(),
			).apply_async()
			
			logger.debug(f"EncodeQueueTranslation{stype}SubView, encode task queued: subtitle_type={subtitle_type}, target_language={lang.language_code}, media={media.id}, user={request.user.id}")
			queued += 1

		if queued == 1:
			messages.success(request, f'Queued {stype}Sub encode for {lang.language_name} ({lang.language_code.upper()}).')
		elif queued > 1:
			messages.success(request, f'Queued {stype}Sub encode for {queued} languages, {language_names}.')

	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')


# Translations: Subtitles with Dubs

def queue_translation_encode_dub(request, pk, subtitle_type):
	""" Validate language selection and queue a translation encode task with dubbed audio. """
	# Is the media available
	media = get_object_or_404(Media, pk=pk, owner=request.user)

	# Is the media ready to be encoded
	if media.status != Media.Status.READY and media.status != Media.Status.FAILED:
		messages.error(request, 'The selected media is not ready. Please wait for the encoding to finish.')
		return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	# Is the there an existing encode already running for this media
	# if not media.encodes.filter(status=Encode.Status.COMPLETE).exists():
	# 	messages.error(request, 'An encode is already running for this media. Please wait for it to finish.')
	# 	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	# Make sure the user selected at least two languages for a MultiSub encode
	if subtitle_type == Encode.SubtitleType.MULTISUB:
		if len(request.POST.getlist('language')) < 2:
			messages.error(request, 'Please select at least two languages or more for a MultiSub.')
			return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	form = EncodeSelectTranslationDubForm(request.POST, media=media)
	if not form.is_valid():
		return redirect_encode_form_errors(request, media, form)

	stt_type = Encode.SttType.TRANSLATION
	if subtitle_type == Encode.SubtitleType.HARDSUB:
		stype = 'Hard'
	elif subtitle_type == Encode.SubtitleType.SOFTSUB:
		stype = 'Soft'
	elif subtitle_type == Encode.SubtitleType.MULTISUB:
		stype = 'Multi'

	languages = form.cleaned_data['language']
	dub_type = form.cleaned_data['dub_type']
	language_names = ', '.join(str(lang) for lang in languages)

	# MultiSub

# ------------------------------------------------------------------------------------------------
# REWRITE TODO: Remove dub_list bc lang_list is looped over in tasks

	if subtitle_type == Encode.SubtitleType.MULTISUB:
		
		# Loop the language list and check if each dub has been created already
		for lang in languages:
			dub = media.dubs.filter(target_language=lang, status=Dub.Status.COMPLETE).order_by('-created_at').first()
			if not dub:
				messages.error(request, dub_missing_message(lang.language_name))
				return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')
			language_id = lang.id
			
			# MultiSub must prepare separate dubbed audio files then 'combine' each of them during encode
			# There is a separate Dub record created for each language.

			if dub_type == Dub.DubType.VOICEOVER:
				chain(
					extract_audio_dub_task.s(media.id, media.owner.id),
					prep_dub_audio_voiceover_task.si(media.id, media.owner.id, dub_type, subtitle_type, language_id),
					encode_caption_dub_task.si(media.id, media.owner.id, dub_type, stt_type, subtitle_type, language_id),
					calculate_checksum_task.s(),
				).apply_async()
			else:
				chain(
					prep_dub_audio_task.s(media.id, media.owner.id, dub_type, subtitle_type, language_id),
					encode_caption_dub_task.si(media.id, media.owner.id, dub_type, stt_type, subtitle_type, language_id),
					calculate_checksum_task.s(),
				).apply_async()

		logger.debug(f"EncodeQueueTranslation{stype}SubDubView, encode task queued: target_languages={language_names}, subtitle_type={subtitle_type}, dub_type={dub_type}, languages={lang_list}, dubs={dub_list}, media={media.id}, user={request.user.id}")
		messages.success(request, f'Queued dubbed {stype}Sub encode for {len(languages)} languages, {language_names}.')

# ------------------------------------------------------------------------------------------------

	# if subtitle_type == Encode.SubtitleType.MULTISUB:
	# 	lang_list = []
	# 	dub_list = []
	# 	for lang in languages:
	# 		dub = media.dubs.filter(target_language=lang, status=Dub.Status.COMPLETE).first()
	# 		if not dub:
	# 			messages.error(request, dub_missing_message(lang.language_name))
	# 			return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')
	# 		lang_list.append(lang.id)
	# 		dub_list.append(dub.id)

	# 	# MultiSub must prepare separate dubbed audio files then 'combine' each of them during encode
	# 	# There is a separate Dub record created for each language.

	# 	if dub_type == Dub.DubType.VOICEOVER:
	# 		chain(
	# 			extract_audio_dub_task.s(media.id, media.owner.id),
	# 			prep_dub_audio_voiceover_task.si(media.id, media.owner.id, dub_type, subtitle_type, dub_list, lang_list),
	# 			encode_caption_dub_task.si(media.id, media.owner.id, dub_type, stt_type, subtitle_type, dub_list, lang_list),
	# 			calculate_checksum_task.s(),
	# 		).apply_async()
	# 	else:
	# 		chain(
	# 			prep_dub_audio_task.s(media.id, media.owner.id, dub_type, subtitle_type, dub_list, lang_list),
	# 			encode_caption_dub_task.si(media.id, media.owner.id, dub_type, stt_type, subtitle_type, dub_list, lang_list),
	# 			calculate_checksum_task.s(),
	# 		).apply_async()

	# 	logger.debug(f"EncodeQueueTranslation{stype}SubDubView, encode task queued: target_languages={language_names}, subtitle_type={subtitle_type}, dub_type={dub_type}, languages={lang_list}, dubs={dub_list}, media={media.id}, user={request.user.id}")
	# 	messages.success(request, f'Queued dubbed {stype}Sub encode for {len(languages)} languages, {language_names}.')

# ------------------------------------------------------------------------------------------------

	# User can select more than one language for HARDSUB & SOFTSUB, each encode by language will be queued.
	# if subtitle_type == Encode.SubtitleType.HARDSUB or subtitle_type == Encode.SubtitleType.SOFTSUB:
	else:
		queued = 0
		for lang in languages:
			dub = media.dubs.filter(target_language=lang, status=Dub.Status.COMPLETE).order_by('-created_at').first()
			if not dub:
				messages.error(request, dub_missing_message(lang.language_name))
				return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')
			language_id = lang.id

			if dub_type == Dub.DubType.VOICEOVER:
				chain(
					extract_audio_dub_task.s(media.id, media.owner.id),
					prep_dub_audio_voiceover_task.si(media.id, media.owner.id, dub_type, subtitle_type, language_id),
					encode_caption_dub_task.si(media.id, media.owner.id, dub_type, stt_type, subtitle_type, language_id),
					calculate_checksum_task.s(),
				).apply_async()
			else:
				chain(
					prep_dub_audio_task.s(media.id, media.owner.id, dub_type, subtitle_type, language_id),
					encode_caption_dub_task.si(media.id, media.owner.id, dub_type, stt_type, subtitle_type, language_id),
					calculate_checksum_task.s(),
				).apply_async()

			logger.debug(f"EncodeQueueTranslation{stype}SubDubView, encode task queued: subtitle_type={subtitle_type}, target_language={lang.language_code}, dub_type={dub_type}, media={media.id}, user={media.owner.id}")
			queued += 1

		if queued == 1:
			messages.success(request, f'Queued dubbed {stype}Sub encode for {lang.language_name} ({lang.language_code.upper()}).')
		elif queued > 1:
			messages.success(request, f'Queued dubbed {stype}Sub encode for {queued} languages, {language_names}.')

	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')
