from django.db import transaction
from django.db.models.signals import post_delete
from django.db.models.signals import pre_save
from django.dispatch import receiver

from .models import Media

from .utils.storage import delete_media_storage_dir


@receiver(post_delete, sender=Media)
def delete_media_storage_on_record_delete(sender, instance, **kwargs):
	"""
	When a Media record is deleted, remove its entire storage folder by media_id
	({user_id}/{media_id}/original|audio|dubs|encodes).
	"""
	user_id = instance.owner_id
	media_id = instance.id
	transaction.on_commit(
		lambda uid=user_id, mid=media_id: delete_media_storage_dir(uid, mid)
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
