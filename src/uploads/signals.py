from django.db import transaction
from django.db.models.signals import post_delete
from django.db.models.signals import pre_save
from django.dispatch import receiver

from .models import ChunkedUpload

# Copied from files.Media app
# This won't work on uploads.ChunkedUpload because these files are not stored as FileFields

@receiver(post_delete, sender=ChunkedUpload)
def delete_media_file(sender, instance, **kwargs):
	files = [
		instance.media_file,
	]

	for f in files:
		if not f:
			continue

		transaction.on_commit(
			lambda f=f: f.delete(save=False)
		)


@receiver(pre_save, sender=ChunkedUpload)
def delete_old_file_on_change(sender, instance, **kwargs):
	if not instance.pk:
		return

	try:
		old = sender.objects.get(pk=instance.pk)
	except sender.DoesNotExist:
		return

	pairs = [
		(old.media_file, instance.media_file),
	]

	for old_file, new_file in pairs:
		if old_file and old_file != new_file:
			transaction.on_commit(
				lambda f=old_file: f.delete(save=False)
			)


@receiver(pre_save, sender=ChunkedUpload)
def delete_replaced_files(sender, instance, **kwargs):
	""" Deletes former files that were previoiusly in database. """
	if not instance.pk:
		return

	try:
		old = sender.objects.get(pk=instance.pk)
	except sender.DoesNotExist:
		return

	pairs = [
		(old.media_file, instance.media_file),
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
