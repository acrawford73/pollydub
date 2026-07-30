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



class Translation(models.Model):
	""" Translation class for translations of media files. """
	class Status(models.TextChoices):
		PENDING = 'Pending'
		QUEUED = 'Queued'
		TRANSLATING = 'Translating'
		COMPLETE = 'Complete'
		FAILED = 'Failed'
	
	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='translations_owner')
	media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='translations')
	target_language = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='translate_targets')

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
		"""Calculate average confidence from all translation segments. Returns percentage (0-100)."""
		result = self.translation_segments.aggregate(avg=Avg('confidence'))
		avg = result['avg']
		return (avg or 0.0) * 100
	
	class Meta:
		ordering = ['-created_at']
		# one translation per media and target language
		constraints = [
			models.UniqueConstraint(fields=["media", "target_language"], name="unique_media_target_language_translation")
		]
		indexes = [
			Index(fields=['media', 'target_language', 'status']),
			Index(fields=['media', 'owner']),
			Index(fields=['owner', '-created_at']),
			Index(fields=['status']),
			Index(fields=['-created_at']),
		]

	def __str__(self):
		return self.media.title


class TranslationSegment(models.Model):
	""" Model for translated segments from transcribed segments. """
	translation = models.ForeignKey(Translation, on_delete=models.CASCADE, related_name='translation_segments')
	idx = models.PositiveIntegerField()
	start = models.FloatField()
	end = models.FloatField()
	text = models.TextField()
	confidence = models.FloatField(default=0.0)

	class Meta:
		ordering = ['idx']
		indexes = [
			Index(fields=['translation', 'idx']),
			Index(fields=['start', 'end']),
			GinIndex(fields=['text'], name='translation_segment_text_gin_idx', opclasses=['gin_trgm_ops']),
		]
		constraints = [
			models.UniqueConstraint(fields=['translation', 'idx'], name='unique_segment_per_translation'),
			models.CheckConstraint(check=Q(end__gt=F('start')), name='translation_segment_end_gt_start'),
		]

	def __str__(self):
		return f"{self.translation.media.title} - {self.idx} - {self.start} - {self.end} - {self.text}"


class TranslationWord(models.Model):
	""" Model for words contained in translated segments. """
	segment = models.ForeignKey(TranslationSegment, on_delete=models.CASCADE, related_name="translation_words")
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
			models.UniqueConstraint(fields=['segment', 'idx'], name='translation_unique_word_per_segment'),
			models.CheckConstraint(check=Q(end__gt=F('start')), name='translation_word_end_gt_start'),
		]
	def __str__(self):
		return f"{self.id}"


class TranslationSentence(models.Model):
	""" Model for translated sentences from transcribed segments. """
	translation = models.ForeignKey(Translation, on_delete=models.CASCADE, related_name='translation_sentences')
	idx = models.PositiveIntegerField()
	start = models.FloatField()
	end = models.FloatField()
	text = models.TextField()

	class Meta:
		ordering = ['idx']
		indexes = [
			Index(fields=['translation', 'idx']),
			Index(fields=['start', 'end']),
		]
		constraints = [
			models.UniqueConstraint(fields=['translation', 'idx'], name='unique_sentence_per_translation'),
			models.CheckConstraint(check=Q(end__gt=F('start')), name='translation_sentence_end_gt_start'),
		]

	def __str__(self):
		return f"{self.translation.media.title} - {self.idx} - {self.start} - {self.end} - {self.text}"


class TranslationEngine(models.Model):
	""" Model for storing translation engines. """
	id = models.SmallAutoField(primary_key=True)
	engine_name = models.CharField(max_length=50, default='', null=False, blank=False)
	description = models.TextField(default='', null=True, blank=True)
	enabled = models.BooleanField(default=True)
	
	class Meta:
		ordering = ['engine_name']
	def __str__(self):
		return self.engine_name


class TranslationMap(models.Model):
	""" 
	Language pair mappings to translation model.
	Assumes some text translation models will work better with some languages.
	Argos Translate models are available for most language pairs.
	Whisper models are available to translate Foreign to English pairs that Argos Translate does not support.
	As of May 2026, Argos only supports ES to PT and PT to ES pairs for foreign to foreign translation.
	"""
	class TranslationModel(models.TextChoices):
		ARGOS_MODEL = 'Argos'
		WHISPER_MODEL = 'Whisper'
	
	id = models.SmallAutoField(primary_key=True)
	language_from = models.ForeignKey(Language, on_delete=models.PROTECT, default=1, related_name='languagesfrom')
	language_to = models.ForeignKey(Language, on_delete=models.PROTECT, default=1, related_name='languagesto')
	translation_model = models.CharField(max_length=32, choices=TranslationModel.choices, default=TranslationModel.ARGOS_MODEL)
	# moving to 
	engine = models.ForeignKey(TranslationEngine, on_delete=models.PROTECT, null=True, blank=True, related_name='translation_map_engines')

	class Meta:
		ordering = ['language_to']
		constraints = [
			models.UniqueConstraint(fields=['language_from', 'language_to'], name='unique_language_pair_translation_model'),
		]
	def __str__(self):
		return f"{self.language_from.language_name} ({self.language_from.language_code.upper()}) to {self.language_to.language_name} ({self.language_to.language_code.upper()})"


# The WhisperModel and ArgosModel tables are only used to keep an administrative 
# record of available Whisper & Argos language models for the system.
# The initial model information is populated through fixtures.
# Ongoing support for these models by the open source community may change and is not guaranteed.

class WhisperModel(models.Model):
	class Device(models.TextChoices):
		CPU = 'CPU'
		GPU = 'GPU'
	class ComputeType(models.TextChoices):
		INT8 = 'int8'
		INT16 = 'int16'
		FLOAT16 = 'float16'
		FLOAT32 = 'float32'
		INT8_FLOAT16 = 'int8_float16'
		INT8_FLOAT32 = 'int8_float32'
		BFLOAT16 = 'bfloat16'
		INT8_BFLOAT16 = 'int8_bfloat16'
	
	id = models.SmallAutoField(primary_key=True)
	model_size = models.CharField(max_length=64, default="", null=False, blank=False, help_text='The model name based on its size.')
	model_size_offline = models.CharField(max_length=64, default="", null=False, blank=False, help_text="The 'offline' converted model folder name.")
	device = models.CharField(max_length=16, choices=Device.choices, default=Device.CPU)
	compute_type = models.CharField(max_length=32, choices=ComputeType.choices, default=ComputeType.INT8, help_text='The quantization for models transformed with CTranslate2.')
	enabled = models.BooleanField(default=True)

	class Meta:
		ordering = ['model_size']
	def __str__(self):
		return self.model_size_offline


class ArgosModel(models.Model):
	'''
	List of language models supported from ArgosTranslate.
	Argos model files are installed through 'argospm install' command.
	https://github.com/argosopentech/argos-translate
	List of available language pairs:
	https://www.argosopentech.com/argospm/index/
	NOTE: There are newer Italian models on Argos' Google Drive:
	https://drive.google.com/drive/folders/11wxM3Ze7NCgOk_tdtRjwet10DmtvFu3i
	'''
	id = models.SmallAutoField(primary_key=True)
	language_name = models.CharField(max_length=50, default="", blank=True)
	model_name = models.CharField(max_length=50, null=True, blank=True)
	language_code_from = models.ForeignKey(Language, on_delete=models.PROTECT, default=1, related_name='argoslanguagecodesfrom')
	language_code_to = models.ForeignKey(Language, on_delete=models.PROTECT, default=1, related_name='argoslanguagecodesto')

	class Meta:
		ordering = ['language_name']
	def __str__(self):
		return self.language_name
