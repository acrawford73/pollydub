import uuid
import datetime

from django.db import models
from django.db.models import Index
from django.contrib.postgres.indexes import GinIndex
from django.db.models import Q, F
from django.db.models import Avg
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


class Transcription(models.Model):
	'''
	Model for transcription tasks.
	'''
	class Status(models.TextChoices):
		PENDING = 'Pending'
		QUEUED = 'Queued'
		TRANSCRIBING = 'Transcribing'
		COMPLETE = 'Complete'
		FAILED = 'Failed'

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='captions_owner')
	media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='captions')  # delete captions if video is deleted
	original_language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='captions_originals')

	started_at = models.DateTimeField(null=True, blank=True)
	finished_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)
	runtime = models.FloatField(null=True, blank=True)
	
	status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING)
	last_error = models.TextField(null=True, blank=True)
	rating = models.SmallIntegerField(null=True, blank=True, default=0)

	def get_absolute_url(self):
		return reverse('media-detail', args=[self.media.id])
	
	@property
	def confidence_average(self):
		"""Calculate average confidence from all transcription segments. Returns percentage (0-100)."""
		result = self.transcription_segments.aggregate(avg=Avg('confidence'))
		avg = result['avg']
		return (avg or 0.0) * 100
	
	class Meta:
		ordering = ['-created_at']
		# one transcription per media and original language
		constraints = [
			models.UniqueConstraint(fields=["media", "original_language"], name="unique_media_original_language_transcription")
		]
		indexes = [
			Index(fields=['media', '-updated_at']),
			Index(fields=['media', 'status']),
			Index(fields=['media', 'owner']),
			Index(fields=['owner', '-created_at']),
			Index(fields=['status']),
			Index(fields=['-created_at']),
		]
	
	def __str__(self):
		return f"{self.media.title}"


class TranscriptionSegment(models.Model):
	""" Model for storing transcribed segments. """
	transcription = models.ForeignKey(Transcription, on_delete=models.CASCADE, related_name='transcription_segments')
	idx = models.PositiveIntegerField(default=0)
	start = models.FloatField(default=0.0)
	end = models.FloatField(default=0.0)
	text = models.TextField(default="")
	confidence = models.FloatField(default=0.0)

	class Meta:
		ordering = ['idx']
		indexes = [
			Index(fields=['transcription', 'idx']),
			Index(fields=['start', 'end']),
			GinIndex(fields=['text'], name='transcription_segment_text_gin_idx', opclasses=['gin_trgm_ops']),
		]
		constraints = [
			models.UniqueConstraint(fields=['transcription', 'idx'], name='unique_segment_per_transcription'),
			models.CheckConstraint(check=Q(end__gt=F('start')), name='transcription_segment_end_gt_start'),
		]
	def __str__(self):
		return f"{self.transcription.media.title} - {self.idx} - {self.start} - {self.end} - {self.text}"


class TranscriptionWord(models.Model):
	segment = models.ForeignKey(TranscriptionSegment, on_delete=models.CASCADE, related_name='transcription_words')
	idx = models.PositiveIntegerField(default=0)
	start = models.FloatField(default=0.0)
	end = models.FloatField(default=0.0)
	text = models.CharField(max_length=100, default="")

	class Meta:
		ordering = ['idx']
		indexes = [
			Index(fields=['segment', 'idx']),
			Index(fields=['start', 'end']),
		]
		constraints = [
			models.UniqueConstraint(fields=['segment', 'idx'], name='transcription_unique_word_per_segment'),
			models.CheckConstraint(check=Q(end__gt=F('start')), name='transcription_word_end_gt_start'),
		]
	def __str__(self):
		return f"{self.id}"


class AlignmentModel(models.Model):
	""" 
	Model for storing wav2vec2.0 alignment model name references for each language.
	Example: https://huggingface.co/jonatasgrosman/wav2vec2-large-xlsr-53-english
	Purpose: To control the alignment models by pre-downloading and storing locally.
	"""
	id = models.SmallAutoField(primary_key=True)
	model_name = models.CharField(max_length=255, default="", help_text="These model names come from HuggingFace.co, referred to 'wav2vec2.0' models.")
	model_language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='whisperx_align_models')

	class Meta:
		ordering = ['model_language']
	def __str__(self):
		return f"{self.model_name} - {self.model_language.language_code.upper()}"
