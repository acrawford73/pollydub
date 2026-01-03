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

from files.models import Media
from languages.models import Language



def dub_path(instance, filename):
	user_id = instance.owner.id
	return f"{user_id}/dubs/{filename}"


class Dub(models.Model):
	""" Model for storing audio dubs of media content """
	class Status(models.TextChoices):
		DUBBING = 'Dubbing'
		COMPLETE = 'Complete'
		FAILED = 'Failed'

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='dub_owners')
	media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='dubs')  # delete dubs if video is deleted
	dub_file = models.FileField(upload_to=dub_path, null=True, blank=True)
	target_language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='dub_languages')

	started_at = models.DateTimeField(null=True, blank=True)
	finished_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)
	runtime = models.FloatField(null=True, blank=True)
	
	status = models.CharField(max_length=32, choices=Status.choices, default=Status.COMPLETE)
	last_error = models.TextField(null=True, blank=True)

	def get_absolute_url(self):
		return reverse('media-detail', args=[self.media.id])
	
	class Meta:
		ordering = ['-created_at']
		# constraints = [
		# 	models.UniqueConstraint(fields=["media", "target_language"], name="unique_media_target_language_translation")
		# ]
		indexes = [
			Index(fields=["media"]),
			Index(fields=['-created']),
		]

	def __str__(self):
		return self.media.title
