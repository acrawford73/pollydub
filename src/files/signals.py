from django.db import transaction
from django.db.models.signals import post_delete
from django.db.models.signals import pre_save
from django.dispatch import receiver

from .models import Media


@receiver(post_delete, sender=Media)
def delete_media_file(sender, instance, **kwargs):
    if not instance.file:
        return
	# Delete the file on a separate transaction to avoid race conditions
    file_field = instance.file
    transaction.on_commit(
        lambda: file_field.delete(save=False)
    )


@receiver(pre_save, sender=Media)
def delete_old_file_on_change(sender, instance, **kwargs):
    if not instance.pk:
        return

    try:
        old = sender.objects.get(pk=instance.pk)
    except sender.DoesNotExist:
        return

    if old.file and old.file != instance.file:
        old_file = old.file
        transaction.on_commit(
            lambda: old_file.delete(save=False)
        )