import logging
import shutil
from pathlib import Path

from django.conf import settings

logger = logging.getLogger('files')

BASE_MEDIA_ROOT = Path(settings.MEDIA_ROOT)



def media_storage_rel_dir(user_id, media_id):
	return f"{user_id}/{media_id}"


def media_storage_abs_dir(user_id, media_id):
	return BASE_MEDIA_ROOT / str(user_id) / str(media_id)


def delete_media_storage_dir(user_id, media_id, context="media delete"):
	""" Delete all files for a media item under {user_id}/{media_id}/. """
	media_dir = media_storage_abs_dir(user_id, media_id)
	if not media_dir.exists():
		logger.debug(f"Media storage folder not found, skipping delete: path={media_dir}, context={context}, media={media_id}, user={user_id}")
		return
	try:
		shutil.rmtree(media_dir)
		logger.info(f"Deleted media storage folder: path={media_dir}, context={context}, media={media_id}, user={user_id}")
	except Exception as e:
		logger.warning(f"Failed to delete media storage folder: path={media_dir}, context={context}, media={media_id}, user={user_id}, error='{e}'")
