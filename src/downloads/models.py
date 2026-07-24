import uuid

from django.db import models
from django.db.models import Index
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.postgres.fields import ArrayField
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation


# Integration of yt-dlp media downloader.

# Why can't I just save to the Media model directly?
# Only successful downloads are saved to the Media model.


def media_path(instance, filename):
	user_id = instance.owner.id
	return f"{user_id}/downloads/{filename}"


class Download(models.Model):
	""" Model for tracking downloads from media platforms. """

	class Status(models.TextChoices):
		PENDING = 'Pending'
		QUEUED = 'Queued'
		DOWNLOADING = 'Downloading'
		COMPLETED = 'Completed'
		CANCELLED = 'Cancelled'
		WARNING = 'Warning'
		FAILED = 'Failed'
	
	class MediaType(models.TextChoices):
		VIDEO = 'video'
		AUDIO = 'audio'

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='downloads')
	download_url = models.URLField(max_length=2048)

	title = models.CharField(max_length=512, default="", null=True, blank=True)
	media_file = models.FileField(upload_to=media_path, max_length=255, null=True, blank=True)
	media_type = models.CharField(max_length=32, choices=MediaType.choices, default=MediaType.VIDEO)
	metadata = models.JSONField(default=dict, blank=True, null=True)

	bytes_downloaded = models.BigIntegerField(default=0)
	file_size = models.BigIntegerField(default=0)

	status = models.CharField(max_length=32, choices=Status.choices, default=Status.QUEUED)
	last_error = models.TextField(blank=True, null=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)
	runtime = models.FloatField(null=True, blank=True)
	completed_at = models.DateTimeField(null=True, blank=True)

	is_validated = models.BooleanField(default=False)
	validation_error = models.TextField(blank=True, null=True)

	# def get_absolute_url(self):
	# 	return reverse('download-list', args=[str(self.id)])
	
	class Meta:
		ordering = ['-created_at']
		indexes = [
			Index(fields=['status', '-created_at']),
			Index(fields=['owner', 'status']),
			Index(fields=['-created_at']),
		]

	def __str__(self):
		return f"{self.download_url}"

	@property
	def progress_percentage(self):
		"""Calculate download progress percentage."""
		if self.file_size == 0:
			return 0
		return min(100, int((self.bytes_downloaded / self.file_size) * 100))

	@property
	def is_complete(self):
		"""Check if download is complete."""
		return self.status == self.Status.COMPLETED and self.bytes_downloaded >= self.file_size


class DownloadPlatform(models.Model):
	""" Supported platforms for downloading media. """
	id = models.SmallAutoField(primary_key=True)
	platform_name = models.CharField(max_length=128, default='', null=False, blank=False, unique=True)
	description = models.CharField(max_length=200, blank=True, null=True)
	enabled = models.BooleanField(default=True)

	class Meta:
		ordering = ['platform_name']
		indexes = [
			Index(fields=['platform_name']),
		]

	def __str__(self):
		return f"{self.platform_name}"
