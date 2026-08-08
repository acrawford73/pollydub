import logging

from django.db import transaction
from django.db.models.signals import post_delete
from django.db.models.signals import pre_delete
from django.db.models.signals import pre_save
from django.dispatch import receiver

from .models import Media

from .utils.storage import delete_media_storage_dir

logger = logging.getLogger('files')


def add_file_name(file_names, file_field):
	if file_field and file_field.name:
		file_names.append(file_field.name)


@receiver(pre_delete, sender=Media)
def collect_media_storage_files_on_record_delete(sender, instance, **kwargs):
	"""
	Collect file names before cascade deletion removes related Dub and Encode rows.
	Spaces cleanup deletes these exact keys after the transaction commits.
	"""
	file_names = []
	add_file_name(file_names, instance.media_file)
	add_file_name(file_names, instance.audio_file)
	add_file_name(file_names, instance.audio_file_dub)

	try:
		for dub in instance.dubs.all().only('dub_file', 'dub_file_preview'):
			add_file_name(file_names, dub.dub_file)
			add_file_name(file_names, dub.dub_file_preview)

		for encode in instance.encodes.all().only('encode_file'):
			add_file_name(file_names, encode.encode_file)
	except Exception as e:
		logger.warning(f"Failed to collect related media storage files before delete: media={instance.id}, user={instance.owner_id}, error='{e}'")

	instance.storage_file_names_for_delete = tuple(dict.fromkeys(file_names))


@receiver(post_delete, sender=Media)
def delete_media_storage_on_record_delete(sender, instance, **kwargs):
	"""
	When a Media record is deleted, remove its entire storage folder by media_id
	({user_id}/{media_id}/original|audio|dubs|encodes).
	"""
	user_id = instance.owner_id
	media_id = instance.id
	file_names = getattr(instance, 'storage_file_names_for_delete', ())
	transaction.on_commit(
		lambda uid=user_id, mid=media_id, names=file_names: delete_media_storage_dir(uid, mid, file_names=names)
	)


@receiver(pre_save, sender=Media)
def delete_old_file_on_change(sender, instance, **kwargs):
	if not instance.pk:
		return

	try:
		old = sender.objects.get(pk=instance.pk)
	except sender.DoesNotExist:
		return

	pairs = [
		(old.media_file, instance.media_file),
		(old.audio_file, instance.audio_file),
	]

	for old_file, new_file in pairs:
		if old_file and old_file != new_file:
			transaction.on_commit(
				lambda f=old_file: f.delete(save=False)
			)


@receiver(pre_save, sender=Media)
def delete_replaced_files(sender, instance, **kwargs):
	if not instance.pk:
		return

	try:
		old = sender.objects.get(pk=instance.pk)
	except sender.DoesNotExist:
		return

	pairs = [
		(old.media_file, instance.media_file),
		(old.audio_file, instance.audio_file),
	]

	for old_file, new_file in pairs:
		if not old_file:
			continue

		if old_file == new_file:
			continue

		old_file_copy = old_file
		transaction.on_commit(
			lambda f=old_file_copy: f.delete(save=False)
		)
