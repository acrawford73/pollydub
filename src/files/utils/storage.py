import hashlib
import logging
import os
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Generator, Optional, Tuple

from django.conf import settings
from django.core.files.storage import storages
from django.db.models.fields.files import FieldFile

logger = logging.getLogger('files')


def storage_supports_local_path(storage) -> bool:
	try:
		storage.path('_')
		return True
	except NotImplementedError:
		return False


def materialize_file_field_to_local(file_field: FieldFile) -> Tuple[Path, Optional[Callable[[], None]]]:
	"""
	Return a local filesystem path for a FileField.
	Remote storage files are copied to a temporary file; run cleanup when returned.
	"""
	if not file_field or not file_field.name:
		raise FileNotFoundError('File field is empty')

	if storage_supports_local_path(file_field.storage):
		local_path = Path(file_field.path)
		if local_path.exists():
			return local_path, None

	suffix = Path(file_field.name).suffix or '.bin'
	fd, temp_name = tempfile.mkstemp(suffix=suffix, prefix='pollydub_')
	os.close(fd)
	temp_path = Path(temp_name)
	try:
		with file_field.open('rb') as src, temp_path.open('wb') as dst:
			shutil.copyfileobj(src, dst)
	except Exception:
		temp_path.unlink(missing_ok=True)
		raise

	def cleanup():
		temp_path.unlink(missing_ok=True)

	return temp_path, cleanup


def local_file_path(file_field: FieldFile) -> Tuple[Path, Optional[Callable[[], None]]]:
	"""Return a local filesystem path for task processing (alias for materialize_file_field_to_local)."""
	return materialize_file_field_to_local(file_field)


@contextmanager
def use_local_file(file_field: FieldFile) -> Generator[Path, None, None]:
	"""Yield a local path for a FileField; cleans up temp files when remote storage was materialized."""
	path, cleanup = local_file_path(file_field)
	try:
		yield path
	finally:
		if cleanup:
			cleanup()


def resolve_media_source_path(media) -> Tuple[Path, Optional[Callable[[], None]]]:
	"""Resolve a local path for a Media object's original file."""
	if media.file_path and os.path.exists(media.file_path):
		return Path(media.file_path), None
	if media.media_file and media.media_file.name:
		return materialize_file_field_to_local(media.media_file)
	raise FileNotFoundError(f"No media file found: media={media.id}")


def attachment_download_url(file_field: FieldFile) -> str:
	"""Return a presigned URL that tells the browser to download instead of display inline."""
	filename = os.path.basename(file_field.name)
	return file_field.storage.url(
		file_field.name,
		parameters={
			'ResponseContentDisposition': f'attachment; filename="{filename}"',
		},
	)


def sha256_file_field(file_field: FieldFile) -> str:
	digest = hashlib.sha256()
	with file_field.open('rb') as f:
		for chunk in iter(lambda: f.read(1024 * 1024), b''):
			digest.update(chunk)
	return digest.hexdigest()


def delete_exact_storage_files(storage, prefix: str, file_names, user_id, media_id, context: str) -> int:
	"""Delete known storage-relative file names without listing the prefix."""
	names_to_delete = [
		prefix,
		prefix.rstrip('/'),
	]
	names_to_delete.extend(file_name for file_name in file_names if file_name)
	names_to_delete = [name for name in dict.fromkeys(names_to_delete) if name]

	deleted_count = 0
	for name in names_to_delete:
		try:
			storage.delete(name)
			deleted_count += 1
		except Exception as e:
			logger.warning(f"Failed to delete media storage file: name={name}, prefix={prefix}, context='{context}', media={media_id}, user={user_id}, error='{e}'")
	logger.info(f"Requested media storage files delete: prefix={prefix}, files={deleted_count}, context='{context}', media={media_id}, user={user_id}")
	return deleted_count


def delete_media_storage_dir(user_id, media_id, context="media delete", file_names=None):
	"""Delete all files for a media item under {user_id}/{media_id}/."""
	prefix = f"{user_id}/{media_id}/"
	file_names = file_names or []

	# Celery tasks write pipeline files directly under MEDIA_ROOT, not via the storage API.
	local_dir = Path(settings.MEDIA_ROOT).resolve() / str(user_id) / str(media_id)
	try:
		if local_dir.exists():
			shutil.rmtree(local_dir)
			logger.info(f"Deleted local media storage folder: path={local_dir}, context='{context}', media={media_id}, user={user_id}")
		else:
			logger.debug(f"Local media storage folder not found, skipping delete: path={local_dir}, context='{context}', media={media_id}, user={user_id}")
	except Exception as e:
		logger.warning(f"Failed to delete local media storage folder: path={local_dir}, context='{context}', media={media_id}, user={user_id}, error='{e}'")

	for temp_root in (settings.DUBS_TEMP_PATH, settings.ENCODES_TEMP_PATH):
		temp_dir = Path(temp_root).resolve() / str(user_id) / str(media_id)
		try:
			if temp_dir.exists():
				shutil.rmtree(temp_dir)
				logger.info(f"Deleted temp media folder: path={temp_dir}, context='{context}', media={media_id}, user={user_id}")
		except Exception as e:
			logger.warning(f"Failed to delete temp media folder: path={temp_dir}, context='{context}', media={media_id}, user={user_id}, error='{e}'")

	try:
		remote_storage = storages['media']
		if storage_supports_local_path(remote_storage):
			if file_names:
				delete_exact_storage_files(remote_storage, prefix, file_names, user_id, media_id, context)
			return

		if file_names:
			delete_exact_storage_files(remote_storage, prefix, file_names, user_id, media_id, context)
			return

		logger.debug(f"No media storage files captured, skipping remote delete: prefix={prefix}, context='{context}', media={media_id}, user={user_id}")
	except Exception as e:
		logger.warning(f"Failed to delete remote media storage: prefix={prefix}, context='{context}', media={media_id}, user={user_id}, error='{e}'")
