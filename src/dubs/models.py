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
from django.contrib.postgres.indexes import GinIndex

from files.models import Media
from languages.models import Language



class Voice(models.Model):
	""" 
	Voice models for dubbing/voiceovers.
	Kokoro-TTS has TTS models for creating voiceovers for video and audio files.
	Voices available: EN-US, EN-GB, JA, CN, ES, FR, HI, IT, PT-BR.
	https://huggingface.co/hexgrad/Kokoro-82M
	https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md
	"""
	class Gender(models.TextChoices):
		MALE = 'Male'
		FEMALE = 'Female'
	voice_name = models.CharField(max_length=50, default='', null=False, blank=False)
	voice_name_kokoro = models.CharField(max_length=50, default='', null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, related_name='voices')
	grade = models.CharField(max_length=2, default='', null=True, blank=True)
	gender = models.CharField(max_length=6, choices=Gender.choices, default=Gender.MALE, null=True, blank=True)
	style = models.CharField(max_length=100, default='', null=True, blank=True)
	default = models.BooleanField(default=False)
	enabled = models.BooleanField(default=True)

	class Meta:
		ordering = ['language', 'grade', 'voice_name']
	def __str__(self):
		if self.style == '':
			return f"{self.language.language_code.upper()}, {self.voice_name}, {self.gender}, {self.grade}"
		else:
			return f"{self.language.language_code.upper()}, {self.voice_name}, {self.gender}, {self.grade}, {self.style}"


def dub_path(instance, filename):
	user_id = instance.owner.id
	return f"{user_id}/dubs/{filename}"


class Dub(models.Model):
	""" Model for storing audio dubs of media content """
	class Status(models.TextChoices):
		PENDING = 'Pending'
		QUEUED = 'Queued'
		DUBBING = 'Dubbing'
		COMPLETE = 'Complete'
		FAILED = 'Failed'

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='dub_owners')
	media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='dubs')
	target_language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='dub_languages')
	dub_file = models.FileField(upload_to=dub_path, null=True, blank=True)
	voice = models.ForeignKey(Voice, on_delete=models.PROTECT, related_name='dub_voices')

	metadata = models.JSONField(default=dict, blank=True)
	checksum_sha256 = models.CharField(max_length=64, null=True, blank=True)

	started_at = models.DateTimeField(null=True, blank=True)
	finished_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)
	runtime = models.FloatField(null=True, blank=True)

	status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING)
	last_error = models.TextField(null=True, blank=True)

	def get_absolute_url(self):
		return reverse('media-detail', args=[self.media.id])

	class Meta:
		ordering = ['-created_at']
		constraints = [
			models.UniqueConstraint(fields=['media', 'target_language', 'voice'], name='unique_media_target_language_voice_dub')
		]
		indexes = [
			Index(fields=['media', 'dub_file']),
			Index(fields=['status']),
			Index(fields=['-created_at']),
			GinIndex(fields=['metadata']),
		]

	def __str__(self):
		return self.media.title


class DubType(models.Model):
	""" Model for storing dub type. """
	type_name = models.CharField(max_length=50, default='', null=False, blank=False)
	description = models.TextField(default='', null=True, blank=True)

	class Meta:
		ordering = ['type_name']
	def __str__(self):
		return self.type_name
