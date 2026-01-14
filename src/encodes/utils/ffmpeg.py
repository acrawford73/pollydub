import os, json, subprocess, shlex
import logging
from django.conf import settings
from django.core.files import File
from pathlib import Path
import tempfile

from files.utils.ffmpeg import run_cmd
from languages.models import Language, Font, FontMap
from encodes.models import Encode
from files.models import Media
from django.contrib.auth import get_user_model

User = get_user_model()

logger = logging.getLogger(__name__)



def burn_srt_into_video(media_id, user_id, src_media_path, srt_path, encode_path, language_id, language_code):
	"""
	Burns captions into video file using FFmpeg.
	Args:
		media_id: Media ID
		src_media_path: media_file path
		srt_path: SRT file path
		encode_path: output encode_file path
		language_id: Target language by id
		language_code: Target language code
		font_file: Font file name
	"""
	logger.debug(f"Burning captions into video: media={media_id}, media_file={src_media_path}, encode_file={encode_path}, srt_path={srt_path})")
	
	language = Language.objects.filter(enabled=True).get(language_code=language_code)
	language_font = language.font.font_name if language else 'Noto Sans Regular'
	if not language:
		logger.error(f"Language not found or not enabled: language={language_code}")
	logger.debug(f"Acquired font: font='{language_font}', language={language_code}, media={media_id}, user={user_id}")

	# Convert paths to absolute Path objects and then to strings
	srt_path_abs = str(Path(srt_path).resolve())
	
	# Handle source and output paths - they might already be absolute
	if os.path.isabs(src_media_path):
		source_path = src_media_path
	else:
		source_path = os.path.join(settings.MEDIA_ROOT, src_media_path)
	
	if os.path.isabs(encode_path):
		output_path = encode_path
	else:
		output_path = os.path.join(settings.MEDIA_ROOT, encode_path)
	
	# Ensure paths are absolute
	source_path = str(Path(source_path).resolve())
	output_path = str(Path(output_path).resolve())
	
	# Verify SRT file exists
	if not os.path.exists(srt_path_abs):
		raise RuntimeError(f"SRT file not found: {srt_path_abs}")
	
	# Use subtitles filter with UTF-8 encoding
	# Escape the path properly for ffmpeg filter: colons need to be escaped as \:
	# Backslashes need to be escaped as \\, and the path should be in single quotes
	srt_path_escaped = srt_path_abs.replace('\\', '\\\\').replace(':', '\\:')
	filter_expr = f"subtitles='{srt_path_escaped}':charenc=UTF-8:force_style='FontName={language_font},FontSize=24,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,BorderStyle=1,Outline=1,Shadow=0,Alignment=2'"

	cmd = [
		settings.FFMPEG_BIN, 
		'-y', 					# overwrite output file
		'-i', source_path,		# source media file
		'-vf', filter_expr, 	# video filter expression, with font info
		'-c:a', 'copy', 		# copy audio stream
		'-c:v', 'libx264', 		# encode video stream
		'-preset', 'medium', 	# safe default encoding speed and quality tradeoff
		'-crf', '18', 			# constant rate factor
		output_path,			# output encode file path
	]

	try:
		run_cmd(cmd)
		logger.info(f"Successfully burned captions into video: from path={src_media_path}, to path={encode_path}, srt_path={srt_path}, media={media_id}, user={user_id}")
		# return output_path
	except RuntimeError as e:
		logger.error(f"Failed to burn captions into video: from path={src_media_path}, to path={encode_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Captions burning failed: from path={src_media_path}, to path={encode_path}, srt_path={srt_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e

	# Create a new encode record and set status to COMPLETE
	try:
		# Get the Language, Media, and User objects from their IDs
		target_language = Language.objects.get(pk=language_id)
		media_obj = Media.objects.get(pk=media_id)
		owner_obj = User.objects.get(pk=user_id)
		
		encode, created = Encode.objects.get_or_create(
			media=media_obj, 
			target_language=target_language, 
			defaults={
				'status': Encode.Status.COMPLETE, 
				'owner': owner_obj,
				'encode_file': encode_path,
			})
		if created:
			logger.debug(f"Created new Encode record: encode.id={encode.id}, media={media_id}, target_language={language_id}, user={user_id}")
		else:
			logger.debug(f"Using existing Encode record: encode.id={encode.id}, media={media_id}, target_language={language_id}, user={user_id}")

	except Exception as e:
		logger.error(f"Failed to create Encode record: media={media_id}, target_language={language_id}, user={user_id}, error='{e}'")
		
		if 'encode' in locals():
			encode.status = Encode.Status.FAILED
			encode.save(update_fields=["status"])
			logger.debug(f"Encode status updated: status={encode.status}, media={media_id}, target_language={language_id}, user={user_id}")
		
		raise RuntimeError(f"Failed to create Encode record: media={media_id}, target_language={language_id}, user={user_id}, error='{str(e)}'") from e

	# Save the encoded file in DB
	with open(output_path, 'rb') as f:
		encode.encode_file.save(Path(output_path).name, File(f), save=False)
	logger.info(f"Encode file saved: encode={encode.id}, task=encode_caption_task, path={output_path}, language={language_code}, media={media_id}, user={user_id}")

	encode.status = Encode.Status.COMPLETE
	encode.save(update_fields=['status'])
	logger.debug(f"Encode status updated: status={encode.status}, media={media_id}, target_language={language_id}, user={user_id}")
	return output_path


def add_srt_into_video(media_id, src_media_path, srt_path, encode_path, target_language):
	""" Add caption into video as subtitle stream. """
	
	return