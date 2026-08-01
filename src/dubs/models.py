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

from files.models import Media
from languages.models import Language



class Voice(models.Model):
	"""
	Voice models for making dubbed audio.
	Kokoro-TTS is used to create dubbed audio files from translations.
	Voices available: EN-US, EN-GB, FR, ES, IT, JA, ZH-CN, HI, PT-BR.
	https://huggingface.co/hexgrad/Kokoro-82M
	https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md
	"""
	class Gender(models.TextChoices):
		MALE = 'Male'
		FEMALE = 'Female'

	id = models.SmallAutoField(primary_key=True)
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
		indexes = [
			Index(fields=['voice_name_kokoro', 'enabled']),
			Index(fields=['language', 'enabled']),
		]
	def __str__(self):
		return f"{self.voice_name}, {self.gender}, {self.grade}"


def dub_path(instance, filename):
	user_id = instance.owner.id
	media_id = instance.media.id
	return f"{user_id}/{media_id}/dubs/{instance.id}/{filename}"


class Dub(models.Model):
	""" Model for storing audio dubs. """
	class Status(models.TextChoices):
		PENDING = 'Pending'
		QUEUED = 'Queued'
		DUBBING = 'Dubbing'
		COMPLETE = 'Complete'
		FAILED = 'Failed'

	class DubType(models.TextChoices):
		VOICEOVER = 'Voiceover'
		REPLACE = 'Replace'
		TRACK = 'Track'

	class AudioCodec(models.TextChoices):
		AAC = 'AAC'
		MP3 = 'MP3'
		PCM = 'PCM'
		WAV = 'WAV'
		FLAC = 'FLAC'
		OGG = 'OGG'
		OPUS = 'OPUS'

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='dub_owners')
	media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='dubs')
	target_language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='dub_languages')
	voice = models.ForeignKey(Voice, on_delete=models.PROTECT, related_name='dub_voices')

	dub_file = models.FileField(upload_to=dub_path, max_length=255, null=True, blank=True, help_text='Dubbed audio file for replace and track dub types. PCM24 WAV format.')
	dub_file_voiceover = models.FileField(upload_to=dub_path, max_length=255, null=True, blank=True, help_text='Dubbed audio file for voiceover dub type. PCM24 WAV format.')
	dub_file_preview = models.FileField(upload_to=dub_path, storage=storages['media'], max_length=255, null=True, blank=True, help_text='Preview of dubbed audio. MP3 format.')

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
			Index(fields=['media', 'target_language', 'status', '-created_at']),
			Index(fields=['media', 'owner', 'target_language', 'status']),
			Index(fields=['status', '-created_at']),
			Index(fields=['owner', '-created_at']),
		]

	def __str__(self):
		return self.media.title


class DubType(models.Model):
	""" 
	Model for storing dub types.
	This model is not used. Dub.DubType class is used instead.
	"""
	id = models.SmallAutoField(primary_key=True)
	name = models.CharField(max_length=50, default='', null=False, blank=False)
	description = models.TextField(default='', null=True, blank=True)

	class Meta:
		ordering = ['name']
	def __str__(self):
		return self.name


class DubPlaylist(models.Model):
	""" 
	Model for storing playlists of dub audio timelines.
	Stores sentence index, start_time, and dub audio file path. 
	This info is used to create a playlist of dub audio files for encoding dubs into a video.
	The start_time sets the starting point when the speech begins. It helps keep the dubbed audio from drifting out of sync with the original audio.
	The audio_path is the location of the dub audio files in the user's media_files/media/{user_id}/{media_id}/dubs/{dub_id} folder.
	"""
	dub = models.ForeignKey(Dub, on_delete=models.CASCADE, related_name='dub_playlists')
	idx = models.PositiveIntegerField(default=1, null=False, blank=False)
	start_time = models.FloatField(default=0.0, null=False, blank=False)
	dub_file = models.CharField(max_length=255, default='', null=False, blank=False)

	class Meta:
		ordering = ['idx']
		indexes = [
			Index(fields=['dub', 'idx']),
		]
		constraints = [
			models.UniqueConstraint(fields=['dub', 'idx'], name='unique_dub_playlist_item'),
		]
	def __str__(self):
		return f"{self.idx}, {self.start_time}, {self.dub_file}"


class DubEngine(models.Model):
	""" Model for storing TTS engines. """
	id = models.SmallAutoField(primary_key=True)
	name = models.CharField(max_length=50, default='', null=False, blank=False)
	description = models.TextField(default='', null=True, blank=True)
	enabled = models.BooleanField(default=True, null=False, blank=False)

	class Meta:
		ordering = ['name']
	def __str__(self):
		return self.name


class DubMap(models.Model):
	"""
	Model for storing language to TTS engine, model, and voice mappings.
	Allows for supporting multiple TTS engines.
	"""
	id = models.SmallAutoField(primary_key=True)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, related_name='dub_map_languages')
	engine = models.ForeignKey(DubEngine, on_delete=models.PROTECT, related_name='dub_map_engines')
	model = models.CharField(max_length=50, default='', null=True, blank=True)
	voice = models.CharField(max_length=50, default='', null=True, blank=True)
	sample_rate = models.IntegerField(default=24000, null=False, blank=False)
	support_ssml = models.BooleanField(default=False, null=False, blank=False)
	support_cloning = models.BooleanField(default=False, null=False, blank=False)
	gpu_required = models.BooleanField(default=False, null=False, blank=False)
	enabled = models.BooleanField(default=True, null=False, blank=False)
	
	class Meta:
		ordering = ['language', 'engine', 'model', 'voice']
		indexes = [
			Index(fields=['language', 'engine', 'model', 'voice']),
		]
	def __str__(self):
		return f"{self.language.language_name} ({self.language.language_code.upper()}) - {self.engine.name}"
