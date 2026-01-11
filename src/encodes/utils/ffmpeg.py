import os, json, subprocess, shlex
import logging
from django.conf import settings
from pathlib import Path
import tempfile

from files.utils.ffmpeg import run_cmd
from languages.models import Language, Font, FontMap

logger = logging.getLogger(__name__)



def burn_srt_into_video(media_id, src_media_path, srt_file_path, encode_path, target_language, font_file=None):
	""" Burns captions into video file using FFmpeg. """
	logger.debug(f"Burning captions into video: media={media_id}, from path={src_media_path}, to path={encode_path}, srt_path={srt_file_path})")
	
	Path(os.path.dirname(encode_path)).mkdir(parents=True, exist_ok=True)
	
	language = Language.objects.get(language_code=target_language)
	if not language:
		logger.error(f"Target language not found or not enabled: language={target_language}")
		raise ValueError(f"Target language not found or not enabled: language={target_language}")
	
	language_font = language.font_names.font_name
	logger.debug(f"Acquired font: language={language}, font={language_font}, media={media_id}, user={user_id}")
	# if not language_font:
	# 	logger.error(f"Font not found: language={language}, font={language_font}")
	# 	raise ValueError(f"Font not found: language={language}")

	# Use subtitles filter with UTF-8 and embedded font for libass
	# On Linux, specify fontsdir so libass can find the font
	# filter_expr = f"subtitles={shlex.quote(srt_file_path)}:charenc=UTF-8:force_style='FontName={language_font}'"
	filter_expr = f"subtitles={shlex.quote(srt_file_path)}:charenc=UTF-8:force_style='FontName=Noto Sans Regular,FontSize=28,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,BorderStyle=1,Outline=1'"
	# env = os.environ.copy()
	# env["FONTCONFIG_FILE"] = env.get("FONTCONFIG_FILE", "")
	# fontconfig_file = settings.FONTCONFIG_FILE
	cmd = [
		settings.FFMPEG_BIN, '-y', 
		'-i', src_media_path,	# source media file
		'-vf', filter_expr, 	# video filter expression, with font info
		'-c:a', 'copy', 		# copy audio stream
		'-c:v', 'libx264', 		# encode video stream
		'-preset', 'medium', 	# preset
		'-crf', '20', 			# constant rate factor
		encode_path, 			# encode path
	]

	try:
		run_cmd(cmd)

	except RuntimeError as e:
		logger.error(f"Failed to burn captions into video: from path={src_media_path}, to path={encode_path}, srt_path={srt_file_path}, media={media_id}, user={user_id}, error='{e}'")
		raise RuntimeError(f"Captions burning failed: from path={src_media_path}, to path={encode_path}, srt_path={srt_file_path}, media={media_id}, user={user_id}, error='{str(e)}'") from e

	# # Create a new encode record and set status to COMPLETE
	# encode, created = Encode.objects.get_or_create(media=media, target_language=target_language, defaults={"status": Encode.Status.COMPLETE, "owner": media.owner})
	# if created:
	# 	logger.debug(f"Created new Encode record: media={media.id}, target_language={target_language}, user={user_id}")
	# else:
	# 	logger.debug(f"Using existing Encode: media={media.id}, target_language={target_language}, user={user_id}")
	# 	encode.status = Encode.Status.COMPLETE
	# 	encode.save(update_fields=["status"])
	# 	logger.debug(f"Encode status updated: status={encode.status}, media={media.id}, target_language={target_language}, user={user_id}")
	# 	logger.info(f"Successfully burned captions into video: from path={src_media_path}, to path={encode_path}, srt_path={srt_file_path}, target_language={target_language}, media={media_id}, user={user_id}")
	return


def add_srt_into_video(media_id, src_media_path, srt_file_path, encode_path, target_language):
	""" Add caption into video as subtitle stream. """
	
	return