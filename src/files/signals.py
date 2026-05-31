from django.db import transaction
from django.db.models.signals import post_delete, pre_delete
from django.db.models.signals import pre_save
from django.dispatch import receiver

from .models import Media
from dubs.models import Dub
from encodes.models import Encode


@receiver(pre_delete, sender=Media)
def collect_encode_files(sender, instance, **kwargs):
	"""
	Collect encode files before Media deletion.
	Since Encode records are deleted via CASCADE, we need to collect
	the encode_file references before the Media instance is deleted.
	"""
	encode_files = []
	encodes = Encode.objects.filter(media=instance)
	for encode in encodes:
		if encode.encode_file:
			encode_files.append(encode.encode_file)
	
	# Store encode files on the instance so they're available in post_delete
	instance._encode_files_to_delete = encode_files


@receiver(pre_delete, sender=Media)
def collect_dub_files(sender, instance, **kwargs):
	"""
	Collect dub files before Media deletion.
	Since Dub records are deleted via CASCADE, we need to collect
	the dub_file references before the Media instance is deleted.
	"""
	dub_files = []
	dubs = Dub.objects.filter(media=instance)
	for dub in dubs:
		if dub.dub_file:
			dub_files.append(dub.dub_file)
		if dub.dub_file_preview:
			dub_files.append(dub.dub_file_preview)
	
	# Store dub files on the instance so they're available in post_delete
	instance._dub_files_to_delete = dub_files


@receiver(post_delete, sender=Media)
def delete_media_file(sender, instance, **kwargs):
	files = [
		instance.media_file,
		instance.audio_file,
	]
	
	# Add encode files collected in pre_delete
	if hasattr(instance, '_encode_files_to_delete'):
		files.extend(instance._encode_files_to_delete)

	# Add dub files collected in pre_delete
	if hasattr(instance, '_dub_files_to_delete'):
		files.extend(instance._dub_files_to_delete)

	for f in files:
		if not f:
			continue

		transaction.on_commit(
			lambda f=f: f.delete(save=False)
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
