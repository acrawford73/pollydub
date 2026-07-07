import hashlib
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Callable, Optional, Tuple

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


def media_storage_prefix(user_id, media_id) -> str:
	"""Return the storage-relative folder prefix for one media item."""
	return f"{user_id}/{media_id}/"


def storage_object_prefix(storage, prefix: str) -> str:
	"""Return the bucket object prefix, including the storage location."""
	location = getattr(storage, 'location', '').strip('/')
	clean_prefix = prefix.strip('/')
	if location:
		return f"{location}/{clean_prefix}/"
	return f"{clean_prefix}/"


def storage_object_name(storage, name: str) -> str:
	"""Return the bucket object name for a storage-relative file name."""
	location = getattr(storage, 'location', '').strip('/')
	clean_name = name.strip('/')
	if location and not clean_name.startswith(f"{location}/"):
		return f"{location}/{clean_name}"
	return clean_name


def delete_s3_storage_files(storage, prefix: str, file_names, user_id, media_id, context: str) -> bool:
	"""Delete exact S3-compatible objects. Return True if handled."""
	if not hasattr(storage, 'connection') or not hasattr(storage, 'bucket_name'):
		return False

	object_prefix = storage_object_prefix(storage, prefix)
	object_names = [
		storage_object_name(storage, prefix),
		storage_object_name(storage, prefix.rstrip('/')),
	]
	object_names.extend(storage_object_name(storage, file_name) for file_name in file_names if file_name)
	objects_to_delete = [{'Key': object_name} for object_name in dict.fromkeys(object_names) if object_name]

	try:
		client = storage.connection.meta.client
		deleted_count = 0
		for index in range(0, len(objects_to_delete), 1000):
			deleted_count += delete_s3_object_batch(client, storage.bucket_name, objects_to_delete[index:index + 1000], object_prefix, user_id, media_id, context)
		logger.info(f"Requested media storage files delete: prefix={object_prefix}, files={deleted_count}, context='{context}', media={media_id}, user={user_id}")
	except Exception as e:
		logger.warning(f"Failed to delete media storage folder: prefix={object_prefix}, context='{context}', media={media_id}, user={user_id}, error='{e}'")
	return True


def delete_s3_object_batch(client, bucket_name: str, objects_to_delete: list, object_prefix: str, user_id, media_id, context: str) -> int:
	"""Delete up to 1000 S3 objects and return the number deleted."""
	response = client.delete_objects(
		Bucket=bucket_name,
		Delete={
			'Objects': objects_to_delete,
			'Quiet': True,
		},
	)
	errors = response.get('Errors', [])
	if errors:
		logger.warning(f"Failed to delete some media storage objects: prefix={object_prefix}, errors={errors}, context='{context}', media={media_id}, user={user_id}")
	return len(objects_to_delete) - len(errors)


def delete_listed_storage_prefix(storage, prefix: str) -> int:
	"""Recursively delete files from storage backends that support listdir."""
	deleted_count = 0
	try:
		directories, files = storage.listdir(prefix)
	except FileNotFoundError:
		return deleted_count

	for filename in files:
		file_path = f"{prefix.rstrip('/')}/{filename}"
		storage.delete(file_path)
		deleted_count += 1

	for directory in directories:
		directory_path = f"{prefix.rstrip('/')}/{directory}/"
		deleted_count += delete_listed_storage_prefix(storage, directory_path)

	return deleted_count


def delete_media_storage_dir(user_id, media_id, context="media delete", file_names=None):
	"""Delete all files for a media item under {user_id}/{media_id}/."""
	storage = storages['media']
	prefix = media_storage_prefix(user_id, media_id)
	file_names = file_names or []

	try:
		if storage_supports_local_path(storage):
			media_dir = Path(storage.path(prefix))
			if not media_dir.exists():
				logger.debug(f"Media storage folder not found, skipping delete: path={media_dir}, context='{context}', media={media_id}, user={user_id}")
				return
			shutil.rmtree(media_dir)
			logger.info(f"Deleted media storage folder: path={media_dir}, context='{context}', media={media_id}, user={user_id}")
			return

		if delete_s3_storage_files(storage, prefix, file_names, user_id, media_id, context):
			return

		deleted_count = delete_listed_storage_prefix(storage, prefix)
		if deleted_count == 0:
			logger.debug(f"Media storage folder not found, skipping delete: prefix={prefix}, context='{context}', media={media_id}, user={user_id}")
			return
		logger.info(f"Deleted media storage folder: prefix={prefix}, files={deleted_count}, context='{context}', media={media_id}, user={user_id}")
	except Exception as e:
		logger.warning(f"Failed to delete media storage folder: prefix={prefix}, context='{context}', media={media_id}, user={user_id}, error='{e}'")
