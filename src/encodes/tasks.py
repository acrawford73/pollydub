import os
import uuid
import datetime
from datetime import timedelta
import logging
from pathlib import Path
import tempfile

from django.conf import settings
from django.core.files import File
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from celery import shared_task, chain, group, Task

from dubs.models import Dub
from encodes.models import Encode, EncodeMultiSubLanguage
from files.models import Media
from languages.models import Language, Font
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment

from dictionaries.utils import apply_profanity_filter_to_text
from dubs.utils import ffmpeg as dubs_ffmpeg
from encodes.utils import ffmpeg as encodes_ffmpeg
from files.utils.ffmpeg import run_cmd, extract_audio_dub
from files.utils.storage import materialize_file_field_to_local, resolve_media_source_path, sha256_file_field
from languages.utils import get_font_settings_for_user
from transcriptions.utils.srt_tools import format_ts

logger = logging.getLogger('encodes')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



def create_srt_file(segments, file_path, language, user_id):
	"""
	Create temporary SRT file for encode.
	Args:
		segments: Queryset or iterator of segments with 'idx', 'start', 'end', 'text' fields
		file_path: Path to the temporary file to write to
		language: Language instance or id for profanity phrase lookup
		user_id: User for profanity filter setting
	"""
	segment_list = list(segments)
	subtitles = "\r\n\r\n".join([
		f"{segment['idx']}\r\n{format_ts(segment['start'])} --> {format_ts(segment['end'])}\r\n{segment['text'] or ''}"
		for segment in segment_list
	])
	subtitles = apply_profanity_filter_to_text(subtitles, language, user_id)
	with open(file_path, 'w', encoding='utf-8') as f:
		f.write(subtitles)


def create_srt_file_multisub(segments, file_path, language, user_id):
	"""
	Create temporary SRT file for encode.
	segments field is already sent as a list of segments.
	Args:
		segments: list of segments with 'idx', 'start', 'end', 'text' fields
		file_path: Path to the temporary file to write to
		language: Language instance or id for profanity phrase lookup
		user_id: User for profanity filter setting
	"""
	segment_list = segments
	subtitles = "\r\n\r\n".join([
		f"{segment['idx']}\r\n{format_ts(segment['start'])} --> {format_ts(segment['end'])}\r\n{segment['text'] or ''}"
		for segment in segment_list
	])
	subtitles = apply_profanity_filter_to_text(subtitles, language, user_id)
	with open(file_path, 'w', encoding='utf-8') as f:
		f.write(subtitles)


def cleanup_encode_file(path, media_id, user_id, context="cleanup"):
	""" Delete an specific encode file on disk. """
	try:
		p = Path(path)
		if p.exists():
			p.unlink(missing_ok=True)
			logger.info(f"Deleted encode file during {context}: path={p}, media={media_id}, user={user_id}")
	except Exception as e:
		logger.warning(f"Failed to delete encode file during {context}: path={path}, media={media_id}, user={user_id}, error='{e}'")


# All tasks use these retry parameters
class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def encode_caption_task(self, media_id, stt_type, subtitle_type, target_language_ids=None):
	"""
	Encode one video with subtitles. 
	Add Transcribed or Translated Subtitles.
	target_language_ids is always a list of language IDs, even if there is only one language.
	Returns the new Encode record id.
	Keep 'target_language_ids=None' for Transcription encodes.
	"""
	media = None
	encode = None
	transcriptions = None
	translations = None

	# ------------------------------------------------------------
	# Phase 1: Check that objects exists first
	# ------------------------------------------------------------

	try:
		media = Media.objects.get(pk=media_id)
		# for logs
		media_id = media.id
		user_id = media.owner.id
		media_orientation = media.metadata.get('orientation')
	except Media.DoesNotExist:
		error_msg = f"Media not found: media={media_id}, task=encode_caption_task"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Skip this taskif already running an encode on this media
	# TODO: review this status logic
	encode = Encode.objects.filter(media=media.id, stt_type=stt_type, subtitle_type=subtitle_type).only('id', 'status').first()
	if encode is not None:
		if encode.status != Encode.Status.COMPLETE and media.status == Media.Status.ENCODING:
			logger.warning(f"Encode already in progress or complete, skipping task: task=encode_caption_task, status={encode.status}, encode={encode.id}, media={media_id}, user={user_id}")
			return None

	if stt_type == Encode.SttType.TRANSCRIPTION:
		# Transcription encodes require one target language IDs
		try:
			transcription = Transcription.objects.select_related('owner', 'original_language__font', 'original_language__font__font_style').get(media=media)
			segments = TranscriptionSegment.objects.filter(transcription=transcription).order_by('idx').values('idx', 'start', 'end', 'text')
			language = transcription.original_language
			language_code = language.language_code
			logger.debug(f"Transcription found: transcription={transcription.id}, task=encode_caption_task, language={language_code}, media={media_id}, user={user_id}")
		except Transcription.DoesNotExist:
			error_msg = f"Transcription not found: task=encode_caption_task, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)
	else:
		# Translation encodes require target language IDs
		if not target_language_ids:
			error_msg = f"Target language IDs required for translation encode: task=encode_caption_task, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)

		if subtitle_type in (Encode.SubtitleType.HARDSUB, Encode.SubtitleType.SOFTSUB) and len(target_language_ids) != 1:
			error_msg = f"HardSub and SoftSub require exactly one target language: task=encode_caption_task, target_language_ids={target_language_ids}, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)

		translation_records = list(
			Translation.objects.select_related('owner', 'target_language__font', 'target_language__font__font_style').filter(
				media=media,
				status=Translation.Status.COMPLETE,
				target_language_id__in=target_language_ids,
			).order_by('target_language__language_name')
		)
		if len(translation_records) != len(target_language_ids):
			error_msg = f"Translation not found for one or more languages: task=encode_caption_task, target_language_ids={target_language_ids}, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)

		if subtitle_type == Encode.SubtitleType.MULTISUB or len(translation_records) > 1:
			translations = translation_records
			language = translations[0].target_language
			language_code = '_'.join(translation.target_language.language_code for translation in translations)
			logger.debug(f"Translations found for MultiSub: task=encode_caption_task, languages={language_code}, media={media_id}, user={user_id}")
		else:
			translation = translation_records[0]
			segments = TranslationSegment.objects.filter(translation=translation).order_by('idx').values('idx', 'start', 'end', 'text')
			language = translation.target_language
			language_code = language.language_code
			logger.debug(f"Translation found: translation={translation.id}, task=encode_caption_task, language={language_code}, media={media_id}, user={user_id}")

	# ------------------------------------------------------------
	# Phase 3: Prepare the final encoded video file path
	# ------------------------------------------------------------

	# Save encoded video in user's encodes folder
	encode_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'encodes'
	encode_dir.mkdir(parents=True, exist_ok=True)

	sub_type = 'hs' if subtitle_type == Encode.SubtitleType.HARDSUB else 'ss' if subtitle_type == Encode.SubtitleType.SOFTSUB else 'ms'
	t_type = 'tc' if stt_type == Encode.SttType.TRANSCRIPTION else 'tl'

	# Get the file extension from the source media name (remote storage has no .path)
	src_media_name = media.media_file.name or media.file_name
	src_media_ext = Path(src_media_name).suffix.lower() if src_media_name else ''

	# HardSub videos MUST be transcoded to MP4 format.
	# SoftSub and MultiSub videos retain the original file extension, because FFmpeg is only inserting subtitle data.
	if subtitle_type == Encode.SubtitleType.HARDSUB:
		src_media_ext = '.mp4'

	encode_file = f"{media.id}_{language_code}_{sub_type}_{t_type}{src_media_ext}"
	encode_path = encode_dir / encode_file

	# Resolve source media to a local path (download from remote storage for FFmpeg when needed)
	src_media_path, src_media_cleanup = resolve_media_source_path(media)

	# Check if same Encode record exists already and delete old video file before creating new video
	try:
		old_encode = Encode.objects.get(media=media, owner=media.owner, target_language=language, stt_type=stt_type, subtitle_type=subtitle_type)
		# Delete old video encode_file if it exists
		if old_encode.encode_file:
			old_encode_file_name = old_encode.encode_file.name
			try:
				old_encode.encode_file.delete(save=False)
				logger.debug(f"Deleted old encode file: name={old_encode_file_name}, task=encode_caption_task, encode={old_encode.id}, media={media_id}, user={user_id}")
			except Exception as e:
				logger.warning(f"Failed to delete old encode file: name={old_encode_file_name}, task=encode_caption_task, encode={old_encode.id}, media={media_id}, user={user_id}, error='{e}'")
	except Encode.DoesNotExist:
		pass  # No existing record, nothing to delete

	# ------------------------------------------------------------
	# Phase 4: SRT + FFmpeg encodes the subtitles into original video (temp file auto-deletes when context exits)
	# ------------------------------------------------------------

	logger.info(f"Starting encode task: task=encode_caption_task, subtitle_type={subtitle_type}, stt_type={stt_type}, media={media_id}, user={user_id}")

	media.status = Media.Status.ENCODING
	media.save(update_fields=['status'])
	logger.debug(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, language={language_code}, user={user_id}")

	try:
		started_at = timezone.now()

		if subtitle_type == Encode.SubtitleType.MULTISUB:

			temp_srt_files = []
			srt_paths = []
			selected_languages = []
			
			try:
				for translation in translations:
					translation_segments = TranslationSegment.objects.filter(translation=translation).order_by('idx').values('idx', 'start', 'end', 'text')
					temp_srt_file = tempfile.NamedTemporaryFile(mode='w+', encoding='utf-8', delete=False, suffix='.srt', dir=tempfile.gettempdir())
					temp_srt_files.append(temp_srt_file)
					create_srt_file(translation_segments, temp_srt_file.name, translation.target_language, user_id)
					srt_paths.append(temp_srt_file.name)
					selected_languages.append(translation.target_language)
					logger.debug(f"Subtitles data written to temporary SRT file: task=encode_caption_task, path={temp_srt_file.name}, language={translation.target_language.language_code}, media={media_id}, user={user_id}")
				
				subtitle_inputs = list(zip(srt_paths, selected_languages))
				logger.info(f"Creating MultiSub video: task=encode_caption_task, media={media_id}, from path={src_media_path}, to path={encode_path}, languages={language_code}, user={user_id}")
				
				encoded_abs_path = encodes_ffmpeg.encode_multisub(media.id, user_id, src_media_path, str(encode_path), subtitle_inputs)
			
			except Exception as e:
				error_msg = f"Error creating MultiSub video: task=encode_caption_task, from path={src_media_path}, to path={encode_path}, languages={language_code}, media={media_id}, user={user_id}, error='{e}'"
				logger.exception(error_msg)
				raise RuntimeError(error_msg) from e
			finally:
				# cleanup the temporary SRT files
				for temp_srt_file in temp_srt_files:
					temp_srt_file.close()
					Path(temp_srt_file.name).unlink(missing_ok=True)
		
		# HardSub, SoftSub
		else:
			with tempfile.NamedTemporaryFile(mode='w+', encoding='utf-8', delete=True, suffix='.srt', dir=tempfile.gettempdir()) as temp_srt_file:
				temp_srt_path = temp_srt_file.name
				create_srt_file(segments, temp_srt_file.name, language, user_id)
				logger.debug(f"Subtitle data written to temporary SRT file: path={temp_srt_path}, task=encode_caption_task, language={language_code}, media={media_id}, user={user_id}")

				if subtitle_type == Encode.SubtitleType.HARDSUB:
					logger.info(f"Creating HardSub video: task=encode_caption_task, from path={src_media_path}, to path={encode_path}, language={language_code}, srt={temp_srt_path}, media={media_id}, user={user_id}")
					language_font, font_style, font_size = get_font_settings_for_user(media.owner, language)

					# Adjust the font size based on the portrait orientation
					if media_orientation == Media.Orientation.PORTRAIT:
						font_size = int(font_size * 0.8)

					encoded_abs_path = encodes_ffmpeg.encode_hardsub(media.id, user_id, src_media_path, temp_srt_path, str(encode_path), language_code, language_font, font_style, font_size)
				
				elif subtitle_type == Encode.SubtitleType.SOFTSUB:
					logger.info(f"Creating SoftSub video: task=encode_caption_task, from path={src_media_path}, to path={encode_path}, language={language_code}, srt={temp_srt_path}, media={media_id}, user={user_id}")
					
					encoded_abs_path = encodes_ffmpeg.encode_softsub(media.id, user_id, src_media_path, temp_srt_path, str(encode_path), language_code, language.language_name_native)
				
				else:
					error_msg = f"Invalid subtitle type: task=encode_caption_task, subtitle_type={subtitle_type}, media={media_id}, user={user_id}"
					logger.error(error_msg)
					raise RuntimeError(error_msg)

		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)

	except Exception as e:
		logger.exception(f"Error creating temporary SRT file or encoding failed: task=encode_caption_task, language={language_code}, media={media_id}, user={user_id}, error='{e}'")
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=['status', 'last_error'])
		logger.debug(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, user={user_id}")
		cleanup_encode_file(encode_path, media_id, user_id, "Phase 4 failure")
		raise RuntimeError(f"Encoding failed: task=encode_caption_task, path={encode_path}, media={media_id}, user={user_id}") from e
	finally:
		if src_media_cleanup:
			src_media_cleanup()

	# ------------------------------------------------------------
	# Phase 5 - Database: Persist results (update_or_create, save file, metadata, statuses)
	# ------------------------------------------------------------

	encode = None
	try:
		with transaction.atomic():
			encode, _ = Encode.objects.select_for_update().update_or_create(
				media=media,
				target_language=language,
				stt_type=stt_type,
				subtitle_type=subtitle_type,
				defaults={
					'owner': media.owner,
					'started_at': started_at,
					'finished_at': finished_at,
					'runtime': runtime,
				}
			)

			# Save the MultiSub languages to M2M table for the encode
			if subtitle_type == Encode.SubtitleType.MULTISUB and target_language_ids:
				EncodeMultiSubLanguage.objects.filter(encode=encode).delete()
				EncodeMultiSubLanguage.objects.bulk_create(
					[
						EncodeMultiSubLanguage(
							encode=encode,
							target_language_id=lang_id
						)
						for lang_id in target_language_ids
					]
				)
				logger.debug(f"Saved MultiSub languages: task=encode_caption_task, target_language_ids={target_language_ids}, encode={encode.id}, media={media_id}, user={user_id}")

		try:
			# Save this encoded video file from /var/tmp/encodes/user_id/media_id/encodes/*.mp4
			encoded_filename = encode_path.name
			with open(encoded_abs_path, 'rb') as f:
				encode.encode_file.save(encoded_filename, File(f), save=False)
				encode.save(update_fields=['encode_file'])
			logger.debug(f"Encode file reference saved in database: encode={encode.id}, task=encode_caption_task, path={encoded_abs_path}, language={language_code}, media={media_id}, user={user_id}")
		except Exception as e:
			error_msg = f"Error saving encode file to database: encode={encode.id}, task=encode_caption_task, path={encoded_abs_path}, language={language_code}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e
		
		# TODO: Add video metadata validation
		# Validate the encoded video file
		is_valid, error_message, metadata = encodes_ffmpeg.get_video_metadata(encoded_abs_path)
		if is_valid:
			encode.status = Encode.Status.COMPLETE
			encode.metadata = metadata or {}
			encode.save(update_fields=['status', 'metadata'])
			logger.debug(f"Encode status updated: status={encode.status}, encode={encode.id}, task=encode_caption_task, language={language_code}, media={media_id}, user={user_id}")
			logger.debug(f"Encode file reference saved in database: encode={encode.id}, task=encode_caption_task, path={encoded_abs_path}, language={language_code}, media={media_id}, user={user_id}")
			media.status = Media.Status.READY
			media.save(update_fields=['status'])
			logger.debug(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, user={user_id}")
			cleanup_encode_file(encode_path, media_id, user_id, "Cleanup old encode file post DB save")

			# Encoding task completed successfully
			logger.info(f"Encoding completed successfully: runtime={runtime}s, task=encode_caption_task, path={encoded_abs_path}, media={media_id}, user={user_id}")
			return encode.id
		else:
			logger.error(f"Invalid encoded video: path={encoded_abs_path}, task=encode_caption_task, media={media_id}, user={user_id}, error='{error_message}'")
			media.status = Media.Status.FAILED
			media.last_error = error_message
			media.save(update_fields=['status', 'last_error'])
			logger.debug(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, user={user_id}")
			encode.status = Encode.Status.FAILED
			encode.last_error = error_message
			encode.save(update_fields=['status', 'last_error'])
			logger.debug(f"Encode status updated: status={encode.status}, task=encode_caption_task, media={media_id}, user={user_id}")
			cleanup_encode_file(encoded_abs_path, media_id, user_id, "Phase 5 failure: invalid metadata")
			raise RuntimeError(f"Invalid encoded video: path={encoded_abs_path}, task=encode_caption_task,media={media_id}, user={user_id}, error='{error_message}'")

	except Exception as e:
		logger.exception(f"Error processing encoding results: media={media_id}, task=encode_caption_task, language={language_code}, user={user_id}, error='{e}'")
		if encode is not None:
			encode.status = Encode.Status.FAILED
			encode.last_error = str(e)
			encode.save(update_fields=['status', 'last_error'])
			logger.debug(f"Encode status updated: status={encode.status}, task=encode_caption_task, media={media_id}, user={user_id}")
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=['status', 'last_error'])
		logger.debug(f"Media status updated: status={media.status}, task=encode_caption_task, media={media_id}, user={user_id}")
		cleanup_encode_file(encoded_abs_path, media_id, user_id, "Phase 5 failure: error processing encoding results")
		raise RuntimeError(f"Error processing encoding results: media={media_id}, task=encode_caption_task, language={language_code}, user={user_id}, error='{str(e)}'") from e


@shared_task(bind=True, base=BaseTaskWithRetry)
def encode_caption_dub_task(self, media_id, user_id, dub_type, stt_type, subtitle_type, dub_ids=None, target_language_ids=None):
	"""
	Encode one video with subtitles and dubbed audio.
	Add Transcribed or Translated Subtitles.
	target_language_ids is always a list of language IDs, even if there is only one language.
	Each dub uses a unique language and voice.
	Returns the new Encode record id.
	"""
	media = None
	dub = None
	encode = None
	translation = None
	translation_segments = None
	dub_cleanups = []

	# ------------------------------------------------------------
	# Phase 1: Check that the records exist
	# ------------------------------------------------------------

	## Initial checks: Media record, Dub record
	# Check that the media exists first
	try:
		media = Media.objects.get(pk=media_id)
		media_id = media.id
		user_id = media.owner.id
		media_orientation = media.metadata.get('orientation')
	except Media.DoesNotExist:
		error_msg = f"Media not found: task=encode_caption_dub_task, dub={dub_id}, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Skip this task if already running an encode on this media
	# The query must include the media, stt_type, subtitle_type, and dub_type to match the unique constraint.
	# TODO: review this status logic
	encode = Encode.objects.filter(media=media_id, owner=user_id, stt_type=stt_type, subtitle_type=subtitle_type, dub_type=dub_type).only('id', 'status').first()
	if encode is not None:
		if encode.status != Encode.Status.COMPLETE and media.status == Media.Status.ENCODING:
			logger.warning(f"Encode already in progress or complete, skipping task: task=encode_caption_dub_task, status={encode.status}, encode={encode.id}, media={media_id}, user={user_id}")
			return None

	# check the dub and language inputs
	if not dub_ids:
		error_msg = f"Dub IDs are required for translation encode: task=encode_caption_dub_task, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)

	# Dubbed encodes only use translations
	# Translation encodes require target language IDs
	if not target_language_ids:
		error_msg = f"Target language IDs are required for translation encode: task=encode_caption_dub_task, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise RuntimeError(error_msg)


	if subtitle_type == Encode.SubtitleType.MULTISUB:
		# Data structure for multisub encodes
		# the intent is to help simplify the dub + subtitle data into one iterable dataset
		dub_bag = []

		for language in target_language_ids:
			
			# Initalize dictionary for each language iteration
			asset = {
				'dub_id': None,
				'dub_file': None,
				'dub_file_preview': None,
				'dub_file_voiceover': None,
				'target_language': None,
				'translation': None,
				'translation_segments': None,
			}

			# Dubs
			try:
				dub = Dub.objects.get(media=media_id, owner=user_id, target_language=language, status=Dub.Status.COMPLETE)
				logger.debug(f"Dub record found: task=encode_caption_dub_task, language={dub.target_language.language_code}, dub={dub.id}, media={media_id}, user={user_id}")

				asset['dub_id'] = dub.id
				# dub_file_preview is on remote storage; dub_file and dub_file_voiceover are local
				asset['dub_file'] = Path(dub.dub_file.path) if dub.dub_file and dub.dub_file.name else None
				asset['dub_file_preview'] = dub.dub_file_preview if dub.dub_file_preview and dub.dub_file_preview.name else None
				asset['dub_file_voiceover'] = Path(dub.dub_file_voiceover.path) if dub.dub_file_voiceover and dub.dub_file_voiceover.name else None
				asset['target_language'] = dub.target_language
			except Dub.DoesNotExist:
				error_msg = f"Dub not found: task=encode_caption_dub_task, media={media_id}, user={user_id}"
				logger.error(error_msg)
				raise RuntimeError(error_msg)

			# Translation
			try:
				translation = Translation.objects.select_related(
						'owner',
						'target_language',
						'target_language__font',
						'target_language__font__font_style',
					).filter(
						media=media,
						owner=media.owner,
						target_language=language,
						status=Translation.Status.COMPLETE,
					).first()
				asset['translation'] = translation
				logger.debug(f"Translation found: task=encode_caption_dub_task, language={translation.target_language.language_code}, translation={translation.id}, dub={dub.id}, media={media_id}, user={user_id}")
			except Translation.DoesNotExist:
				error_msg = f"Translation record does not exist: task=encode_caption_dub_task, language={translation.target_language.language_code}, dub={dub.id}, media={media_id}, user={user_id}, error='{e}'"
				logger.exception(error_msg)
				raise RuntimeError(error_msg)

			# TranslationSegment
			try:
				translation_segments = TranslationSegment.objects.filter(translation=translation).order_by('idx').values('idx', 'start', 'end', 'text')
				asset['translation_segments'] = list(translation_segments) if translation_segments else None
				logger.debug(f"Translation segments found: task=encode_caption_dub_task, language={translation.target_language.language_code}, translation={translation.id}, dub={dub.id}, media={media_id}, user={user_id}")
			except TranslationSegment.DoesNotExist:
				error_msg = f"TranslationSegment records do not exist: task=encode_caption_dub_task, language={translation.target_language.language_code}, media={media_id}, user={user_id}, error='{e}'"
				logger.exception(error_msg)
				raise RuntimeError(error_msg)

			dub_bag.append(asset)

	else:
		# There is only one language for HS & SS
		target_language_id = target_language_ids[0]

		# Pull Translation records based on language IDs
		translation = Translation.objects.select_related(
				'owner',
				'target_language',
				'target_language__font',
				'target_language__font__font_style',
			).filter(
				media=media,
				owner=media.owner,
				status=Translation.Status.COMPLETE,
				target_language=target_language_id,
			).first()

		if not translation:
			error_msg = f"Translation not found for one or more languages: task=encode_caption_dub_task, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)

		target_language = translation.target_language

		logger.debug(f"Translation found: translation={translation.id}, task=encode_caption_dub_task, language={target_language.language_code}, media={media_id}, user={user_id}")

		try:
			translation_segments = TranslationSegment.objects.filter(translation=translation).order_by('idx').values('idx', 'start', 'end', 'text')
			logger.debug(f"Translation segments found: task=encode_caption_dub_task, translation={translation.id}, media={media_id}, user={user_id}")
		except TranslationSegment.DoesNotExist:
			error_msg = f"Translation segments not found: task=encode_caption_dub_task, translation={translation.id}, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)

		# Pull Dub records based on language IDs
		dub_id = dub_ids[0]
		dub = Dub.objects.select_related('owner', 'target_language').filter(
			media=media,
			owner=user_id,
			pk=dub_id,
			target_language=translation.target_language,
			status=Dub.Status.COMPLETE,
		).first()

		if not dub:
			error_msg = f"Dub not found for language: language={target_language.language_code}, task=encode_caption_dub_task, dub_id={dub_id}, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)
	

		# ------------------------------------------------------------
		# Phase 2: Choose the source audio based on DubType
		# ------------------------------------------------------------

		if dub_type == 'Preview':
			if not dub.dub_file_preview or not dub.dub_file_preview.name:
				error_msg = f"Dubbed audio preview file not found: dub_type={dub_type}, language={target_language.language_code}, media={media_id}, user={user_id}"
				logger.error(error_msg)
				raise RuntimeError(error_msg)
			dubbed_audio_path, dub_audio_cleanup = materialize_file_field_to_local(dub.dub_file_preview)
			if dub_audio_cleanup:
				dub_cleanups.append(dub_audio_cleanup)
		elif dub_type == Dub.DubType.VOICEOVER:
			if not dub.dub_file_voiceover or not dub.dub_file_voiceover.name:
				error_msg = f"Dubbed audio voiceover file not found: dub_type={dub_type}, language={target_language.language_code}, media={media_id}, user={user_id}"
				logger.error(error_msg)
				raise RuntimeError(error_msg)
			dubbed_audio_path = Path(dub.dub_file_voiceover.path)
		else:
			if not dub.dub_file or not dub.dub_file.name:
				error_msg = f"Dubbed audio file not found: dub_type={dub_type}, language={target_language.language_code}, media={media_id}, user={user_id}"
				logger.error(error_msg)
				raise RuntimeError(error_msg)
			dubbed_audio_path = Path(dub.dub_file.path)

		if not dubbed_audio_path.exists():
			error_msg = f"Dubbed audio file not found: path={dubbed_audio_path}, language={target_language.language_code}, media={media_id}, user={user_id}"
			logger.error(error_msg)
			raise RuntimeError(error_msg)


	# ------------------------------------------------------------
	# Phase 3: Prepare the final encoded video file path
	# ------------------------------------------------------------

	# Compile language codes for logs and file naming
	if subtitle_type == Encode.SubtitleType.MULTISUB:
		language_codes = '_'.join(asset['target_language'].language_code for asset in dub_bag)
	else:
		language_codes = target_language.language_code

	# Save encoded video from ffmpeg into user's encodes folder
	encode_dir = BASE_MEDIA_ROOT / str(user_id) / str(media_id) / 'encodes'
	encode_dir.mkdir(parents=True, exist_ok=True)

	sub_type = 'hs' if subtitle_type == Encode.SubtitleType.HARDSUB else 'ss' if subtitle_type == Encode.SubtitleType.SOFTSUB else 'ms'
	t_type = 'tl'
	d_type = 'dv' if dub_type == Dub.DubType.VOICEOVER else 'dr' if dub_type == Dub.DubType.REPLACE else 'dt'

	# Get the file extension from the source media name (remote storage has no .path)
	src_media_name = media.media_file.name or media.file_name
	# src_media_ext = Path(src_media_name).suffix.lower() if src_media_name else ''

	# Encodes with Dubs MUST be encoded in MP4 format.
	src_media_ext = '.mp4'

	encode_file = f"{media.id}_{language_codes}_{sub_type}_{t_type}_{d_type}{src_media_ext}"
	encode_path = encode_dir / encode_file

	# ???
	# Resolve source media to a local path (download from remote storage for FFmpeg when needed)
	src_media_path, src_media_cleanup = resolve_media_source_path(media)

	# Check if same Encode record exists already and delete old video file before creating new video
	# is this even needed? Just overwrite it!
	try:
		old_encode = Encode.objects.get(media=media, owner=media.owner, target_language=target_language, dub_type=dub_type, stt_type=stt_type, subtitle_type=subtitle_type)
		# Delete old video encode_file if it exists
		if old_encode.encode_file:
			old_encode_file_name = old_encode.encode_file.name
			try:
				old_encode.encode_file.delete(save=False)
				logger.debug(f"Deleted old encode file: name={old_encode_file_name}, task=encode_caption_dub_task, encode={old_encode.id}, media={media_id}, user={user_id}")
			except Exception as e:
				logger.warning(f"Failed to delete old encode file: name={old_encode_file_name}, task=encode_caption_dub_task, encode={old_encode.id}, media={media_id}, user={user_id}, error='{e}'")
	except Encode.DoesNotExist:
		pass  # No existing record, nothing to delete

	# -----------------------------------------------------------------
	# Phase 4: SRT + FFmpeg (temp file auto-deletes when context exits)
	# -----------------------------------------------------------------

	if subtitle_type == Encode.SubtitleType.MULTISUB:
		logger.info(f"Starting dubbed encode task: subtitle_type={subtitle_type}, stt_type={stt_type}, dub_type={dub_type}, languages={language_codes}, task=encode_caption_dub_task, media={media_id}, user={user_id}")
	else:
		logger.info(f"Starting dubbed encode task: subtitle_type={subtitle_type}, stt_type={stt_type}, dub_type={dub_type}, language={target_language.language_code}, task=encode_caption_dub_task, media={media_id}, user={user_id}")

	media.status = Media.Status.ENCODING
	media.save(update_fields=['status'])
	logger.debug(f"Media status updated: status={media.status}, task=encode_caption_dub_task, media={media_id}, user={user_id}")

	started_at = timezone.now()

	# MultiSub
	try:
		if subtitle_type == Encode.SubtitleType.MULTISUB:

			dubbed_audio_paths = []
			temp_srt_files = []
			srt_paths = []
			selected_languages = []

			for asset in dub_bag:
				# Dub
				dub_id = asset['dub_id']
				dub_file = asset['dub_file'] if asset['dub_file'] else None
				dub_file_preview = asset['dub_file_preview'] if asset['dub_file_preview'] else None
				dub_file_voiceover = asset['dub_file_voiceover'] if asset['dub_file_voiceover'] else None
				target_language = asset['target_language']

				# Translation
				translation = asset['translation']
				translation_segments = asset['translation_segments']

				# Grab the correct dubbed audio path based on DubType
				if dub_type == 'Preview':
					if not dub_file_preview:
						error_msg = f"Dubbed audio preview file not found: target_language={target_language.language_code}, task=encode_caption_dub_task, dub={dub_id}, media={media_id}, user={user_id}"
						logger.error(error_msg)
						raise RuntimeError(error_msg)
					dubbed_audio_path, dub_cleanup = materialize_file_field_to_local(dub_file_preview)
					if dub_cleanup:
						dub_cleanups.append(dub_cleanup)
				elif dub_type == Dub.DubType.VOICEOVER:
					dubbed_audio_path = dub_file_voiceover
				else:
					dubbed_audio_path = dub_file

				if not dubbed_audio_path.exists():
					error_msg = f"Dubbed audio file not found: path={dubbed_audio_path}, target_language={target_language.language_code}, task=encode_caption_dub_task, dub={dub_id}, media={media_id}, user={user_id}"
					logger.error(error_msg)
					raise RuntimeError(error_msg)

				dubbed_audio_paths.append(dubbed_audio_path)

				# Subtitle SRT file(s)
				temp_srt_file = tempfile.NamedTemporaryFile(mode='w+', encoding='utf-8', delete=False, suffix='.srt', dir=tempfile.gettempdir())
				temp_srt_files.append(temp_srt_file)

				create_srt_file_multisub(translation_segments, temp_srt_file.name, target_language, user_id)

				srt_paths.append(temp_srt_file.name)
				selected_languages.append(target_language)
				logger.debug(f"Subtitles data written to temporary SRT file: task=encode_caption_dub_task, path={temp_srt_file.name}, language={target_language.language_code}, media={media_id}, user={user_id}")

			dub_sub_data = list(zip(dubbed_audio_paths, srt_paths, selected_languages))
			# subtitle_inputs = list(zip(srt_paths, selected_languages))

			logger.info(f"Creating MultiSub video: task=encode_caption_dub_task, from path={src_media_path}, to path={encode_path}, languages={selected_languages}, dub={dub_id}, media={media_id}, user={user_id}")
			encoded_abs_path = encodes_ffmpeg.encode_multisub_dub(media.id, user_id, dub_type, src_media_path, str(encode_path), dub_sub_data)
			# encoded_abs_path = encodes_ffmpeg.encode_multisub_dub(media.id, user_id, dub_id, dub_type, dubbed_audio_path_list, src_media_path, str(encode_path), subtitle_inputs)
	
		# HardSub, SoftSub
		# TODO: REFACTOR so that HS & SS use the same loop over dub_bag
		else:
			with tempfile.NamedTemporaryFile(mode='w+', encoding='utf-8', delete=True, suffix='.srt', dir=tempfile.gettempdir()) as temp_srt_file:
				temp_srt_path = temp_srt_file.name
				create_srt_file(translation_segments, temp_srt_file.name, target_language, user_id)
				logger.debug(f"Subtitle data written to temporary SRT file: path={temp_srt_path}, task=encode_caption_dub_task, language={target_language.language_code}, media={media_id}, user={user_id}")

				if subtitle_type == Encode.SubtitleType.HARDSUB:
					logger.info(f"Creating HardSub video: task=encode_caption_dub_task, from path={src_media_path}, to path={encode_path}, language={target_language.language_code}, srt={temp_srt_path}, media={media_id}, user={user_id}")
					language_font, font_style, font_size = get_font_settings_for_user(media.owner, target_language)

					# Adjust the font size based on the portrait orientation
					if media_orientation == Media.Orientation.PORTRAIT:
						font_size = int(font_size * 0.8)

					encoded_abs_path = encodes_ffmpeg.encode_hardsub_dub(media.id, user_id, dub_id, dub_type, str(dubbed_audio_path), src_media_path, temp_srt_path, str(encode_path), target_language.language_code, target_language.language_name_native, language_font, font_style, font_size)
					# encoded_abs_path = encodes_ffmpeg.encode_hardsub_dub(media.id, user_id, dub_type, src_media_path, str(encode_path), target_language, target_language.font, target_language.font.font_style, target_language.font.font_size, dub_sub_data)

				elif subtitle_type == Encode.SubtitleType.SOFTSUB:
					logger.info(f"Creating SoftSub video: task=encode_caption_dub_task, from path={src_media_path}, to path={encode_path}, language={target_language.language_code}, srt={temp_srt_path}, media={media_id}, user={user_id}")

					encoded_abs_path = encodes_ffmpeg.encode_softsub_dub(media.id, user_id, dub_id, dub_type, str(dubbed_audio_path), src_media_path, temp_srt_path, str(encode_path), target_language.language_code, target_language.language_name_native)
					# encoded_abs_path = encodes_ffmpeg.encode_softsub_dub(media.id, user_id, dub_type, src_media_path, str(encode_path), target_language.language_code, target_language.language_name_native, dub_sub_data)		
				else:
					error_msg = f"Invalid subtitle type! (MUST be MultiSub|HardSub|SoftSub): task=encode_caption_dub_task, subtitle_type={subtitle_type}, media={media_id}, user={user_id}"
					logger.error(error_msg)
					raise RuntimeError(error_msg)



#------------------------------------------------------------------------------------------------
# REWRITE

		# # MultiSub
		# if subtitle_type == Encode.SubtitleType.MULTISUB:

		# 	temp_srt_files = []
		# 	srt_paths = []
		# 	selected_languages = []

		# 	try:
		# 		for translation in translations:
		# 			translation_segments = TranslationSegment.objects.filter(translation=translation).order_by('idx').values('idx', 'start', 'end', 'text')
		# 			temp_srt_file = tempfile.NamedTemporaryFile(mode='w+', encoding='utf-8', delete=False, suffix='.srt', dir=tempfile.gettempdir())
		# 			temp_srt_files.append(temp_srt_file)
		# 			create_srt_file(translation_segments, temp_srt_file.name, translation.target_language, user_id)
		# 			srt_paths.append(temp_srt_file.name)
		# 			selected_languages.append(translation.target_language)
		# 			logger.debug(f"Subtitles data written to temporary SRT file: task=encode_caption_dub_task, path={temp_srt_file.name}, language={translation.target_language.language_code}, media={media_id}, user={user_id}")

		# 		subtitle_inputs = list(zip(srt_paths, selected_languages))
		# 		logger.info(f"Creating MultiSub video: task=encode_caption_dub_task, from path={src_media_path}, to path={encode_path}, languages={language_code}, media={media_id}, user={user_id}")
				
		# 		encoded_abs_path = encodes_ffmpeg.encode_multisub_dub(media.id, user_id, dub_id, dub_type, dubbed_audio_path_list, src_media_path, str(encode_path), subtitle_inputs)
			
		# 	except Exception as e:
		# 		error_msg = f"Error creating MultiSub video: task=encode_caption_dub_task, from path={src_media_path}, to path={encode_path}, languages={language_code}, media={media_id}, user={user_id}, error='{e}'"
		# 		logger.exception(error_msg)
		# 		raise RuntimeError(error_msg) from e
		# 	finally:
		# 		# cleanup the temporary SRT files
		# 		for temp_srt_file in temp_srt_files:
		# 			temp_srt_file.close()
		# 			Path(temp_srt_file.name).unlink(missing_ok=True)

		# # HardSub, SoftSub
		# else:
		# 	with tempfile.NamedTemporaryFile(mode='w+', encoding='utf-8', delete=True, suffix='.srt', dir=tempfile.gettempdir()) as temp_srt_file:
		# 		temp_srt_path = temp_srt_file.name
		# 		create_srt_file(segments, temp_srt_file.name, language, user_id)
		# 		logger.debug(f"Subtitle data written to temporary SRT file: path={temp_srt_path}, task=encode_caption_dub_task, language={language_code}, media={media_id}, user={user_id}")

		# 		if subtitle_type == Encode.SubtitleType.HARDSUB:
		# 			logger.info(f"Creating HardSub video: task=encode_caption_dub_task, from path={src_media_path}, to path={encode_path}, language={language_code}, srt={temp_srt_path}, media={media_id}, user={user_id}")
		# 			language_font, font_style, font_size = get_font_settings_for_user(media.owner, language)

		# 			# Adjust the font size based on the portrait orientation
		# 			if media_orientation == Media.Orientation.PORTRAIT:
		# 				font_size = int(font_size * 0.8)

		# 			encoded_abs_path = encodes_ffmpeg.encode_hardsub_dub(media.id, user_id, dub_id, dub_type, str(dubbed_audio_path), src_media_path, temp_srt_path, str(encode_path), language_code, language_font, font_style, font_size)
				
		# 		elif subtitle_type == Encode.SubtitleType.SOFTSUB:
		# 			logger.info(f"Creating SoftSub video: task=encode_caption_dub_task, from path={src_media_path}, to path={encode_path}, language={language_code}, srt={temp_srt_path}, media={media_id}, user={user_id}")
					
		# 			encoded_abs_path = encodes_ffmpeg.encode_softsub_dub(media.id, user_id, dub_id, dub_type, str(dubbed_audio_path), src_media_path, temp_srt_path, str(encode_path), language_code, language.language_name_native)
				
		# 		else:
		# 			error_msg = f"Invalid subtitle type: task=encode_caption_dub_task, subtitle_type={subtitle_type}, media={media_id}, user={user_id}"
		# 			logger.error(error_msg)
		# 			raise RuntimeError(error_msg)

#------------------------------------------------------------------------------------------------

		finished_at = timezone.now()
		runtime = round((finished_at - started_at).total_seconds(), 3)

	except Exception as e:
		logger.exception(f"Error creating temporary SRT file or encoding failed: language={target_language.language_code}, task=encode_caption_dub_task, media={media_id}, user={user_id}, error='{e}'")
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=['status', 'last_error'])
		logger.debug(f"Media status updated: status={media.status}, task=encode_caption_dub_task, media={media_id}, user={user_id}")
		cleanup_encode_file(encode_path, media_id, user_id, "Phase 4 failure")
		raise RuntimeError(f"Encoding failed: task=encode_caption_dub_task, path={encode_path}, target_language={target_language.language_code}, media={media_id}, user={user_id}") from e
	finally:
		if src_media_cleanup:
			src_media_cleanup()
		for dub_cleanup in dub_cleanups:
			dub_cleanup()

	# ------------------------------------------------------------
	# Phase 5 - Database: Persist results (update_or_create, save file, metadata, statuses)
	# ------------------------------------------------------------

	encode = None
	try:
		with transaction.atomic():
			encode, _ = Encode.objects.select_for_update().update_or_create(
				media=media,
				target_language=target_language,
				stt_type=stt_type,
				subtitle_type=subtitle_type,
				dub_type=dub_type,
				defaults={
					'owner': media.owner,
					'started_at': started_at,
					'finished_at': finished_at,
					'runtime': runtime,
				}
			)

			# Save the MultiSub languages to M2M table for the encode
			if subtitle_type == Encode.SubtitleType.MULTISUB and target_language_ids:
				EncodeMultiSubLanguage.objects.filter(encode=encode).delete()
				EncodeMultiSubLanguage.objects.bulk_create(
					[
						EncodeMultiSubLanguage(
							encode=encode,
							target_language_id=lang_id
						)
						for lang_id in target_language_ids
					]
				)
				logger.debug(f"Saved MultiSub languages: task=encode_caption_dub_task, languages={language_codes}, encode={encode.id}, media={media_id}, user={user_id}")

		try:
			# Save this encoded video file from /var/tmp/encodes/user_id/media_id/*.mp4
			encoded_filename = encode_path.name
			with open(encoded_abs_path, 'rb') as f:
				encode.encode_file.save(encoded_filename, File(f), save=False)
				encode.save(update_fields=['encode_file'])
			logger.debug(f"Encode file reference saved in database: path={encoded_abs_path}, languages={language_codes}, task=encode_caption_dub_task, encode={encode.id}, media={media_id}, user={user_id}")
		except Exception as e:
			error_msg = f"Error saving encode file to database: task=encode_caption_dub_task, path={encoded_abs_path}, languages={language_codes}, encode={encode.id}, media={media_id}, user={user_id}, error='{e}'"
			logger.exception(error_msg)
			raise RuntimeError(error_msg) from e

		# TODO: Add video metadata validation
		# Validate the encoded video file
		is_valid, error_message, metadata = encodes_ffmpeg.get_video_metadata(encoded_abs_path)
		if is_valid:
			encode.status = Encode.Status.COMPLETE
			encode.metadata = metadata or {}
			encode.save(update_fields=['status', 'metadata'])
			logger.debug(f"Encode status updated: status={encode.status}, languages={language_codes}, task=encode_caption_dub_task, encode={encode.id}, media={media_id}, user={user_id}")
			logger.debug(f"Encode file reference saved in database: path={encoded_abs_path}, languages={language_codes}, task=encode_caption_dub_task, encode={encode.id}, media={media_id}, user={user_id}")
			media.status = Media.Status.READY
			media.save(update_fields=['status'])
			logger.debug(f"Media status updated: status={media.status}, task=encode_caption_dub_task, media={media_id}, user={user_id}")
			cleanup_encode_file(encode_path, media_id, user_id, "Cleanup old encode file post DB save")
			
			# Encoding task completed successfully
			logger.info(f"Dubbed encoding completed successfully: runtime={runtime}s, path={encoded_abs_path}, task=encode_caption_dub_task, media={media_id}, user={user_id}")
			return encode.id
		else:
			logger.error(f"Invalid encoded video: path={encoded_abs_path}, task=encode_caption_dub_task, media={media_id}, user={user_id}, error='{error_message}'")
			media.status = Media.Status.READY
			media.last_error = error_message
			media.save(update_fields=['status', 'last_error'])
			logger.debug(f"Media status updated: status={media.status}, task=encode_caption_dub_task, media={media_id}, user={user_id}")
			encode.status = Encode.Status.FAILED
			encode.last_error = error_message
			encode.save(update_fields=['status', 'last_error'])
			logger.debug(f"Encode status updated: status={encode.status}, task=encode_caption_dub_task, encode={encode.id}, media={media_id}, user={user_id}")
			cleanup_encode_file(encoded_abs_path, media_id, user_id, "Phase 5 failure: invalid metadata")
			raise RuntimeError(f"Invalid encoded video: path={encoded_abs_path}, task=encode_caption_dub_task, encode={encode.id},  media={media_id}, user={user_id}, error='{error_message}'")

	except Exception as e:
		logger.exception(f"Error processing encoding results: languages={language_codes}, task=encode_caption_dub_task, media={media_id}, user={user_id}, error='{e}'")
		if encode is not None:
			encode.status = Encode.Status.FAILED
			encode.last_error = str(e)
			encode.save(update_fields=['status', 'last_error'])
			logger.debug(f"Encode status updated: status={encode.status}, task=encode_caption_dub_task, encode={encode.id}, media={media_id}, user={user_id}")
		media.status = Media.Status.FAILED
		media.last_error = str(e)
		media.save(update_fields=['status', 'last_error'])
		logger.debug(f"Media status updated: status={media.status}, task=encode_caption_dub_task, media={media_id}, user={user_id}")
		cleanup_encode_file(encoded_abs_path, media_id, user_id, "Phase 5 failure: error processing encoding results")
		raise RuntimeError(f"Error processing encoding results: languages={language_codes}, task=encode_caption_dub_task, media={media_id}, user={user_id}, error='{str(e)}'") from e


@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={'max_retries': 2, 'countdown': 10})
def calculate_checksum_task(self, encode_id):
	"""Calculate SHA256 checksum for encode file and update checksum_sha256 field"""
	try:
		encode = Encode.objects.select_related('owner', 'media').get(pk=encode_id)
		user_id = encode.owner.id
		media_id = encode.media.id
		logger.info(f"Starting checksum calculation: encode={encode.id}, task=calculate_checksum_task, media={media_id}, user={user_id}")
		logger.debug(f"Encode record retrieved: encode{encode.id}, task=calculate_checksum_task, media={media_id}, user={user_id}")
	except Encode.DoesNotExist:
		logger.error(f"Encode record not found: encode={encode_id}, task=calculate_checksum_task")
		raise

	if not encode.encode_file or not encode.encode_file.name:
		error_msg = f"No encode file found: encode={encode.id}, task=calculate_checksum_task, media={media_id}, user={user_id}"
		logger.error(error_msg)
		raise ValueError(error_msg)

	logger.debug(f"Calculating SHA256 checksum: encode={encode.id}, task=calculate_checksum_task, file={encode.encode_file.name}, media={media_id}, user={user_id}")
	try:
		checksum = sha256_file_field(encode.encode_file)
		logger.info(f"Encode checksum calculated: checksum={checksum}, task=calculate_checksum_task, encode={encode.id}, file={encode.encode_file.name}, media={media_id}, user={user_id}")
		encode.checksum_sha256 = checksum
		encode.save(update_fields=["checksum_sha256"])
		logger.debug(f"Encode checksum updated: checksum={checksum}, task=calculate_checksum_task, encode={encode.id}, file={encode.encode_file.name}, media={media_id}, user={user_id}")
		return checksum
	except Exception as e:
		logger.exception(f"Error calculating checksum: encode={encode.id}, task=calculate_checksum_task, file={encode.encode_file.name}, media={media_id}, user={user_id}, error='{e}'")
		encode.status = Encode.Status.FAILED
		encode.last_error = str(e)
		encode.save(update_fields=["last_error"])
		return None


@shared_task(bind=True, base=BaseTaskWithRetry)
def cleanup_encode_temp_files_task(self):
	"""
	Cleanup encode temp files.
	Deletes files inside the encodes temp folder older than the configured hours.
	Path: /var/tmp/encodes/user_id/*.mp4
	"""
	# change this to config values
	encode_temp_path = Path(settings.ENCODES_TEMP_PATH)
	logger.info(f"Starting cleanup of encode temp files: task=cleanup_encode_temp_files_task, path={encode_temp_path}")

	now = timezone.now()
	cleanup_hours_ago = now - timedelta(hours=settings.TEMP_CLEANUP_HOURS)

	try:
		# Delete all files inside the encode temp directory, older than the configured hours
		if encode_temp_path.exists():
			# Get list of user_id folders inside the encode temp directory
			user_ids = [f.name for f in encode_temp_path.iterdir() if f.is_dir()]
			for user_id in user_ids:
				for file in (encode_temp_path / user_id).iterdir():
					if file.is_file() and file.stat().st_mtime < cleanup_hours_ago.timestamp():
						file_path = file.path
						file.unlink(missing_ok=True)
						logger.debug(f"Deleted temporary encode file: task=cleanup_encode_temp_files_task, path={file_path}")
		else:
			logger.error(f"Temporary encode folder not found: task=cleanup_encode_temp_files_task, path={encode_temp_path}")
			# raise RuntimeError(f"Temporary encode folder not found: task=cleanup_encode_temp_files_task, path={encode_temp_path}")
	except Exception as e:
		error_msg = f"Error cleaning up encode temp files: task=cleanup_encode_temp_files_task, path={encode_temp_path}, error='{e}'"
		logger.exception(error_msg)
		raise RuntimeError(error_msg) from e
	
	logger.info(f"Cleanup of encode temp files completed: task=cleanup_encode_temp_files_task, path={encode_temp_path}")
	return None
