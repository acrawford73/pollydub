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

from languages.models import Language
from files.models import Media


ENCODE_RESOLUTIONS = (
	(1080, "1080"),
	(720, "720"),
	(480, "480"),
	(360, "360"),
	(240, "240"),
)

class EncodeProfile(models.Model):
	"""Encode Profile model
	Keeps information for each video encoding profile
	"""
	class EncodeExtension(models.TextChoices):
		MP4 = "mp4"

	class EncodeCodec(models.TextChoices):
		H264 = "h264"
		# H265 = "h265"
		
	profile_name = models.CharField(max_length=100)
	extension = models.CharField(max_length=10, choices=EncodeExtension.choices, default=EncodeExtension.MP4)
	resolution = models.IntegerField(choices=ENCODE_RESOLUTIONS, default=720)
	codec = models.CharField(max_length=10, choices=EncodeCodec.choices, default=EncodeCodec.H264)
	description = models.TextField(blank=True)
	enabled = models.BooleanField(default=True)

	def __str__(self):
		return self.profile_name

	class Meta:
		ordering = ["resolution"]


def encode_path(instance, filename):
	user_id = instance.owner.id
	return f"{user_id}/encodes/{filename}"


class Encode(models.Model):
	"""
	Model for encoded videos with captions burnt-in
	Refers back to original media
	These videos will be available for download by the owner
	"""
	class Status(models.TextChoices):
		PENDING = 'Pending'
		ENCODING = 'Encoding'
		COMPLETE = 'Complete'
		FAILED = 'Failed'

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='encode_users')
	media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='encodes')
	target_language = models.ForeignKey(Language, on_delete=models.PROTECT, related_name='encode_target_languages')
	file_name = models.FileField(upload_to=encode_path, null=True, blank=True)
	encode_profile = models.ForeignKey(EncodeProfile, on_delete=models.PROTECT, related_name='profiles')

	created_at = models.DateTimeField(default=timezone.now)
	started_at = models.DateTimeField(null=True, blank=True)
	finished_at = models.DateTimeField(null=True, blank=True)
	runtime = models.FloatField(null=True, blank=True)
	
	status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING)
	last_error = models.TextField(blank=True, null=True)

	class Meta:
		ordering = ['-created_at']
		# Constraint to ensure only one encode per media and target language is created
		# NO, multiple encodes for same media and target language are allowed, because of the selected encode profile.
		# constraints = [
		# 	models.UniqueConstraint(fields=['media', 'target_language'], name='unique_encode_per_media_and_target_language')
		# ]
		indexes = [
			models.Index(fields=['media', 'target_language'])
		]
	def __str__(self):
		return str(self.id)
