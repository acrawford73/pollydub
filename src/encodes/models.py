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
from django.core.files.storage import storages

from files.models import Media
from languages.models import Language
from dubs.models import Dub


VIDEO_RESOLUTIONS = (
	(1080, '1080'),
	(720, '720'),
	(480, '480'),
	(360, '360'),
	(240, '240'),
)

class EncodeProfile(models.Model):
	"""
	Encoding profiles for each video encoding profile.
	Isn't needed for burning or inserting subtitles into video with FFmpeg.
	Will be needed if compression support is added.
	"""
	class EncodeExtension(models.TextChoices):
		MP4 = 'mp4'
		MKV = 'mkv'
		MOV = 'mov'
	
	class EncodeCodec(models.TextChoices):
		H264 = 'H264'
		H265 = 'H265'
		VP9 = 'VP9'
		AV1 = 'AV1'

	id = models.SmallAutoField(primary_key=True)
	profile_name = models.CharField(max_length=100)
	extension = models.CharField(max_length=10, choices=EncodeExtension.choices, default=EncodeExtension.MP4)
	resolution = models.IntegerField(choices=VIDEO_RESOLUTIONS, default=720)
	codec = models.CharField(max_length=10, choices=EncodeCodec.choices, default=EncodeCodec.H264)
	description = models.CharField(max_length=500, null=True, blank=True, help_text='500 characters max.')
	enabled = models.BooleanField(default=True)

	class Meta:
		ordering = ['-resolution']
	def __str__(self):
		return f"{self.profile_name} - {self.resolution}p - {self.codec.upper()}"


def encode_path(instance, filename):
	user_id = instance.owner.id
	media_id = instance.media.id
	return f"{user_id}/{media_id}/encodes/{filename}"


class Encode(models.Model):
	"""
	Model for encoded videos with subtitles.
	These videos will be available for download by the owner.
	"""
	class SttType(models.TextChoices):
		TRANSCRIPTION = 'Transcription'
		TRANSLATION = 'Translation'

	class SubtitleType(models.TextChoices):
		HARDSUB = 'HardSub'
		SOFTSUB = 'SoftSub'
		MULTISUB = 'MultiSub'
	
	class Status(models.TextChoices):
		PENDING = 'Pending'
		QUEUED = 'Queued'
		ENCODING = 'Encoding'
		COMPLETE = 'Complete'
		FAILED = 'Failed'

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='encode_users')
	media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='encodes')
	target_language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='encode_languages')

	stt_type = models.CharField(max_length=32, choices=SttType.choices, default=SttType.TRANSCRIPTION)
	subtitle_type = models.CharField(max_length=32, choices=SubtitleType.choices, default=SubtitleType.HARDSUB)
	dub_type = models.CharField(max_length=32, choices=Dub.DubType.choices, null=True, blank=True, help_text='When this encode contains dubbed audio, it will contain a dub type.')

	encode_profile = models.ForeignKey(EncodeProfile, on_delete=models.PROTECT, null=True, blank=True, related_name='profiles')
	encode_file = models.FileField(upload_to=encode_path, storage=storages['media'], max_length=255, null=True, blank=True)
	metadata = models.JSONField(default=dict, blank=True)
	checksum_sha256 = models.CharField(max_length=64, null=True, blank=True)

	started_at = models.DateTimeField(null=True, blank=True)
	finished_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)
	runtime = models.FloatField(null=True, blank=True)

	status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING)
	last_error = models.TextField(blank=True, null=True)

	def get_absolute_url(self):
		return reverse('media-detail', args=[self.media.id])

	class Meta:
		ordering = ['-created_at']
		constraints = [
			models.UniqueConstraint(fields=['media', 'target_language', 'stt_type', 'subtitle_type', 'dub_type'], name='unique_media_target_language_dub_encode')
		]
		indexes = [
			Index(fields=['media', 'encode_file']),
			Index(fields=['media', 'stt_type', 'subtitle_type', 'dub_type']),
			Index(fields=['media', 'owner']),
			Index(fields=['status', '-created_at']),
			Index(fields=['owner', '-created_at']),
		]

	def __str__(self):
		return str(self.id)


class EncodeMultiSubLanguage(models.Model):
	""" Many to Many model for storing selected languages for MultiSub encoded videos. """
	encode = models.ForeignKey(Encode, on_delete=models.CASCADE, related_name='encode_multisub_languages')
	target_language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='encode_multisub_target_languages')

	class Meta:
		ordering = ['target_language']
		verbose_name_plural = 'Encode MultiSub Languages'
		constraints = [
			models.UniqueConstraint(fields=['encode', 'target_language'], name='unique_encode_target_language')
		]
	def __str__(self):
		return f"{self.target_language.language_name} ({self.target_language.language_code})"
