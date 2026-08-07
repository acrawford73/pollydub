import uuid
import datetime

from django.db import models
from django.db.models import Index
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.postgres.fields import ArrayField
from django.core.files.storage import storages

from languages.models import Language



class ContentType(models.Model):
	id = models.SmallAutoField(primary_key=True)
	content = models.CharField(max_length=50, default="", null=False, blank=False)
	class Meta:
		ordering = ['content']
	def __str__(self):
		return self.content


def media_path(instance, filename):
	user_id = instance.owner.id
	return f"{user_id}/{instance.id}/original/{filename}"

def audio_path(instance, filename):
	user_id = instance.owner.id
	return f"{user_id}/{instance.id}/audio/{filename}"


class Media(models.Model):
	"""
	Model for original video and audio assets.
	Extracted audio path also placed here.
	"""
	class Status(models.TextChoices):
		READY = 'Ready'
		PENDING = 'Pending'
		QUEUED = 'Queued'
		PROCESSING = 'Processing'
		TRANSCRIBING = 'Transcribing'
		TRANSLATING = 'Translating'
		ENCODING = 'Encoding'
		DUBBING = 'Dubbing'
		FAILED = 'Failed'

	class MediaType(models.TextChoices):
		VIDEO = 'video'
		AUDIO = 'audio'

	class Orientation(models.TextChoices):
		PORTRAIT = 'portrait'
		LANDSCAPE = 'landscape'
		SQUARE = 'square'

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False) 
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='medias')
	title = models.CharField(default="", max_length=255, null=False, blank=False)
	description = models.CharField(max_length=500, null=True, blank=True, help_text='500 characters max.')
	original_language = models.ForeignKey(Language, on_delete=models.CASCADE, null=True, blank=True, related_name='media_originals', help_text='If the detected language is incorrect, please change it to the correct language.')
	
	media_file = models.FileField(upload_to=media_path, storage=storages['media'], max_length=255, null=True, blank=True, help_text='Original media file, video or audio.')  # stored as media_id.extension
	audio_file = models.FileField(upload_to=audio_path, max_length=255, null=True, blank=True, help_text='Extracted audio file for Whisper. PCM16 format.')  # stored as media_id_whisper.wav
	audio_file_dub = models.FileField(upload_to=audio_path, max_length=255, null=True, blank=True, help_text='Extracted audio file for Dubs. PCM24 format.')  # stored as media_id_dub.wav

	file_name = models.CharField(max_length=255, default="", help_text='File name of the original media file.')  # media_id.extension
	file_path = models.CharField(max_length=4096, default="", help_text='Path to the original media file.')
	file_size = models.BigIntegerField(default=0)

	content_type = models.ForeignKey(ContentType, on_delete=models.PROTECT, null=True, blank=True, related_name='media_content_types')
	media_type = models.CharField(max_length=5, choices=MediaType.choices, default=MediaType.VIDEO)
	metadata = models.JSONField(default=dict, blank=True)
	checksum_sha256 = models.CharField(max_length=64, null=True, blank=True)

	status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING)
	last_error = models.TextField(blank=True, null=True)

	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	def get_absolute_url(self):
		return reverse('media-list')

	class Meta:
		ordering = ['-created_at']
		verbose_name_plural = 'Media'
		indexes = [
			Index(fields=['status', '-created_at']),
			Index(fields=['owner', '-created_at']),
			Index(fields=['owner', 'media_type']),
		]

	def __str__(self):
		return self.title


class MediaStatus(models.Model):
	id = models.SmallAutoField(primary_key=True)
	status = models.CharField(max_length=32, default='', null=False, blank=False, unique=True)
	class Meta:
		ordering = ['status']
		verbose_name_plural = 'Media status'
	def __str__(self):
		return self.status


class MediaFormat(models.Model):
	class MediaType(models.TextChoices):
		VIDEO = 'video'
		AUDIO = 'audio'

	id = models.SmallAutoField(primary_key=True)
	media_format = models.CharField(max_length=32, null=False, blank=False, unique=True)
	media_extension = models.CharField(max_length=32, null=False, blank=False)
	media_format_name = models.CharField(max_length=64, null=False, blank=False)
	media_type = models.CharField(max_length=5, choices=MediaType.choices, default=MediaType.VIDEO, null=False, blank=False)
	
	class Meta:
		ordering = ['media_format']
		indexes = [
			Index(fields=['media_type']),
		]

	def __str__(self):
		return str(self.media_format) + " (" + str(self.media_format_name) + ")"
