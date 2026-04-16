import uuid
import datetime

from django.db import models
from django.db.models import Index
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
		TRANSCRIBING = 'Transcribing'
		COMPLETE = 'Complete'
		FAILED = 'Failed'

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='captions_owner')
	media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='captions')  # delete captions if video is deleted
	original_language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='captions_originals')
	# rtl = models.BooleanField(default=False)

	started_at = models.DateTimeField(null=True, blank=True)
	finished_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)
	runtime = models.FloatField(null=True, blank=True)
	
	status = models.CharField(max_length=32, choices=Status.choices, default=Status.COMPLETE)
	last_error = models.TextField(null=True, blank=True)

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
		# one transcription per media
		constraints = [
			models.UniqueConstraint(fields=["media", "original_language"], name="unique_media_original_language_transcription")
		]
		indexes = [
			models.Index(fields=["media", "original_language"])
		]
	
	def __str__(self):
		return f"{self.media.title}"


class TranscriptionWord(models.Model):
	""" Model for storing all words with timings for a transcripion. """
	transcription = models.ForeignKey(Transcription, on_delete=models.CASCADE, related_name='transcription_words')
	idx = models.PositiveIntegerField(default=0)
	start = models.FloatField(default=0.0)
	end = models.FloatField(default=0.0)
	text = models.CharField(max_length=100, default="")

	class Meta:
		ordering = ['idx']
		indexes = [
			models.Index(fields=['transcription', 'idx']),
			models.Index(fields=['start', 'end']),
		]
		constraints = [
			models.UniqueConstraint(fields=['transcription', 'idx'], name='transcription_unique_word'),
			models.CheckConstraint(check=Q(end__gt=F('start')), name='transcription_word_end_gt_start'),
		]
	def __str__(self):
		return f"{self.id}"


class TranscriptionSegment(models.Model):
	"""
	Model for storing transcribed segments. Words are combined into sentences.
	Sentences are cut depending on segmentation rules for subtitles.
	"""
	transcription = models.ForeignKey(Transcription, on_delete=models.CASCADE, related_name='transcription_segments')
	idx = models.PositiveIntegerField(default=0)
	start = models.FloatField(default=0.0)
	end = models.FloatField(default=0.0)
	text = models.TextField(default="")
	confidence = models.FloatField(default=0.0)

	class Meta:
		ordering = ['idx']
		indexes = [
			models.Index(fields=['transcription', 'idx']),
			models.Index(fields=['start', 'end']),
		]
		constraints = [
			models.UniqueConstraint(fields=['transcription', 'idx'], name='unique_segment_per_transcription'),
			models.CheckConstraint(check=Q(end__gt=F('start')), name='transcription_segment_end_gt_start'),
		]
	def __str__(self):
		return f"{self.transcription.media.title} - {self.idx} - {self.start} - {self.end} - {self.text}"


# class TranscriptionSegment(models.Model):
# 	""" Model for storing transcribed segments. """
# 	transcription = models.ForeignKey(Transcription, on_delete=models.CASCADE, related_name='transcription_segments')
# 	idx = models.PositiveIntegerField(default=0)
# 	start = models.FloatField(default=0.0)
# 	end = models.FloatField(default=0.0)
# 	text = models.TextField(default="")
# 	confidence = models.FloatField(default=0.0)

# 	class Meta:
# 		ordering = ['idx']
# 		indexes = [
# 			models.Index(fields=['transcription', 'idx']),
# 			models.Index(fields=['start', 'end']),
# 		]
# 		constraints = [
# 			models.UniqueConstraint(fields=['transcription', 'idx'], name='unique_segment_per_transcription'),
# 			models.CheckConstraint(check=Q(end__gt=F('start')), name='transcription_segment_end_gt_start'),
# 		]
# 	def __str__(self):
# 		return f"{self.transcription.media.title} - {self.idx} - {self.start} - {self.end} - {self.text}"


# class TranscriptionWord(models.Model):
# 	segment = models.ForeignKey(TranscriptionSegment, on_delete=models.CASCADE, related_name='transcription_words')
# 	# idx_segment = models.PositiveIntegerField(default=0)
# 	idx = models.PositiveIntegerField(default=0)
# 	start = models.FloatField(default=0.0)
# 	end = models.FloatField(default=0.0)
# 	text = models.CharField(max_length=100, default="")

# 	class Meta:
# 		ordering = ['idx']
# 		indexes = [
# 			models.Index(fields=['segment', 'idx']),
# 			models.Index(fields=['start', 'end']),
# 		]
# 		constraints = [
# 			models.UniqueConstraint(fields=['segment', 'idx'], name='transcription_unique_word_per_segment'),
# 			models.CheckConstraint(check=Q(end__gt=F('start')), name='transcription_word_end_gt_start'),
# 		]
# 	def __str__(self):
# 		return f"{self.id}"
