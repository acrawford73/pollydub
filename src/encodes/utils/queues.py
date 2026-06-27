# Transcription: Subtitles only

def queue_transcription_encode(request, pk, subtitle_type):
	"""Queue a transcription encode task."""
	media = get_object_or_404(Media, pk=pk, owner=request.user)
	stt_type = Encode.SttType.TRANSCRIPTION

	chain(encode_caption_task.s(media.id, stt_type, subtitle_type), calculate_checksum_task.s()).apply_async()

	logger.debug(f"EncodeQueueTranscriptionView, encode task queued: subtitle_type={subtitle_type}, media={media.id}, user={request.user.id}")
	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')


# Translations: Subtitles only

def queue_translation_encode(request, pk, subtitle_type):
	"""Validate language selection and queue a translation encode task."""
	media = get_object_or_404(Media, pk=pk, owner=request.user)
	form = EncodeSelectTranslationForm(request.POST, media=media)
	if not form.is_valid():
		return redirect_encode_form_errors(request, media, form)

	languages = form.cleaned_data['language']
	if len(languages) != 1:
		messages.error(request, 'Select only one language for HardSubs or SoftSubs.')
		return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	lang = languages[0]
	stt_type = Encode.SttType.TRANSLATION

	chain(encode_caption_task.s(media.id, stt_type, subtitle_type, [lang.id]), calculate_checksum_task.s(),).apply_async()
	
	logger.debug(f"EncodeQueueTranslationView, encode task queued: subtitle_type={subtitle_type}, target_language={lang.language_code.upper()}, media={media.id}, user={request.user.id}")
	# messages.success(request, f'Queued {subtitle_type} encode for {lang}.')
	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')


def queue_translation_encode_multisub(request, pk):
	"""Validate language selection and queue a multi-subtitle translation encode task."""
	media = get_object_or_404(Media, pk=pk, owner=request.user)
	multisub_min_message = 'Please select at least two languages or more for a MultiSub.'
	if len(request.POST.getlist('language')) < 2:
		messages.error(request, multisub_min_message)
		return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	form = EncodeSelectTranslationForm(request.POST, media=media)
	if not form.is_valid():
		return redirect_encode_form_errors(request, media, form)

	languages = form.cleaned_data['language']
	if len(languages) < 2:
		messages.error(request, multisub_min_message)
		return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')
	language_ids = [lang.id for lang in languages]
	stt_type = Encode.SttType.TRANSLATION
	subtitle_type = Encode.SubtitleType.MULTISUB

	chain(encode_caption_task.s(media.id, stt_type, subtitle_type, language_ids), calculate_checksum_task.s()).apply_async()

	language_names = ', '.join(str(lang) for lang in languages)
	logger.debug(f"EncodeQueueTranslationMultiSubView, encode task queued: subtitle_type={subtitle_type}, target_languages={language_names}, media={media.id}, user={request.user.id}")
	# messages.success(request, f'Queued {subtitle_type} encode for {language_names}.')
	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')


# Translations: Subtitles and Dubs - work in progress

def queue_translation_encode_dub(request, pk, subtitle_type, dub, dub_type):
	"""Validate language selection and queue a translation encode task."""
	media = get_object_or_404(Media, pk=pk, owner=request.user)
	form = EncodeSelectTranslationDubForm(request.POST, media=media)
	if not form.is_valid():
		return redirect_encode_form_errors(request, media, form)

	languages = form.cleaned_data['language']
	dub_type = form.cleaned_data['dub_type']

	if len(languages) != 1:
		messages.error(request, 'Select only one language for HardSubs or SoftSubs.')
		return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	lang = languages[0]
	stt_type = Encode.SttType.TRANSLATION

	chain(encode_caption_dub_task.s(media.id, dub.id, dub_type, stt_type, subtitle_type, [lang.id]), calculate_checksum_task.s(),).apply_async()
	
	logger.debug(
		f"EncodeQueueTranslationDubView, encode task queued: subtitle_type={subtitle_type}, "
		f"target_language={lang.language_code.upper()}, dub={dub.id}, dub_type={dub_type}, media={media.id}, user={request.user.id}"
	)
	# messages.success(request, f'Queued {subtitle_type} encode for {lang}.')
	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')


def queue_translation_encode_multisub_dub(request, pk, dub, dub_type):
	"""Validate language selection and queue a multi-subtitle translation encode task."""
	media = get_object_or_404(Media, pk=pk, owner=request.user)
	multisub_min_message = 'Please select at least two languages or more for a MultiSub.'
	if len(request.POST.getlist('language')) < 2:
		messages.error(request, multisub_min_message)
		return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')

	form = EncodeSelectTranslationForm(request.POST, media=media)
	if not form.is_valid():
		return redirect_encode_form_errors(request, media, form)

	languages = form.cleaned_data['language']
	if len(languages) < 2:
		messages.error(request, multisub_min_message)
		return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')
	language_ids = [lang.id for lang in languages]
	
	stt_type = Encode.SttType.TRANSLATION
	subtitle_type = Encode.SubtitleType.MULTISUB

	chain(encode_caption_dub_task.s(media.id, dub.id, dub_type, stt_type, subtitle_type, language_ids), calculate_checksum_task.s()).apply_async()

	language_names = ', '.join(str(lang) for lang in languages)
	logger.debug(f"EncodeQueueTranslationMultiSubDubView, encode task queued: subtitle_type={subtitle_type}, target_languages={language_names}, media={media.id}, user={request.user.id}")
	# messages.success(request, f'Queued {subtitle_type} encode for {language_names}.')
	return redirect(reverse('media-detail', kwargs={'pk': media.pk}) + '#nav-encodes')
