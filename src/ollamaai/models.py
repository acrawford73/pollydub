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

from transcriptions.models import Transcription
from languages.models import Language


class Summary(models.Model):
	""" Model for storing Ollama summary results. """
	class Status(models.TextChoices):
		PENDING = 'Pending'
		QUEUED = 'Queued'
		SUMMARIZING = 'Summarizing'
		COMPLETE = 'Complete'
		FAILED = 'Failed'

	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ollama_summaries')
	transcription = models.ForeignKey(Transcription, on_delete=models.CASCADE, related_name='ollama_summaries')

	summary_text = models.TextField(null=False, blank=False, help_text='The text to summarize.')
	language = models.ForeignKey(Language, on_delete=models.CASCADE, null=True, blank=True)
	
	started_at = models.DateTimeField(null=True, blank=True)
	finished_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)
	runtime = models.FloatField(null=True, blank=True)

	status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING)
	last_error = models.TextField(null=True, blank=True)

	def get_absolute_url(self):
		return reverse('ollama-summary-detail', args=[self.id])

	def __str__(self):
		return f"{self.transcription.media.title}"

	class Meta:
		ordering = ['-created_at']
		verbose_name_plural = 'Summaries'
		indexes = [
			Index(fields=['transcription', 'owner', 'status']),
			Index(fields=['transcription', 'owner', '-updated_at']),
			Index(fields=['status', '-created_at']),
			Index(fields=['owner', '-created_at']),
		]


class Keyword(models.Model):
	""" Model for storing Ollama keywords results. """
	summary = models.ForeignKey(Summary, on_delete=models.CASCADE, related_name='keywords')
	keyword = models.TextField(default='', null=False, blank=False, help_text='The text to extract keywords from.')
	weight = models.FloatField(null=True, blank=True, help_text='The weight of the keyword in the summary.')

	def get_absolute_url(self):
		return reverse('ollama-keywords-detail', args=[self.id])

	def __str__(self):
		return f"{self.keyword}"

	class Meta:
		ordering = ['keyword']
