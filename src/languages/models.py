from django.conf import settings
from django.db import models
from django.urls import reverse
from django.contrib.contenttypes.fields import GenericForeignKey


class FontStyle(models.Model):
	""" 
	Supported system Font styles.
	These styled fonts must be installed under /home/user/.fonts/
	"""
	style = models.CharField(max_length=50, default="", null=False, blank=False)
	class Meta:
		ordering = ['style']
	def __str__(self):
		return self.style


class Font(models.Model):
	"""
	Supported system Fonts for HardSub videos.
	These fonts must be installed under /home/user/.fonts/
	"""
	font_name = models.CharField(max_length=50, default="", null=False, blank=False, unique=True)
	font_style = models.ForeignKey(FontStyle, on_delete=models.PROTECT, null=True, blank=True, related_name='font_styles')
	font_size = models.IntegerField(default=24, null=False, blank=False, help_text='The subtitle font size in points.')
	enabled = models.BooleanField(default=True)

	class Meta:
		ordering = ['font_name']
	def __str__(self):
		return f"{self.font_name} {self.font_style.style if self.font_style else ''}"


# class FontMap(models.Model):
# 	""" Supported fonts and styles. """
# 	font = models.ForeignKey(Font, on_delete=models.PROTECT, null=True, blank=True, related_name='map_fonts')
# 	style = models.ForeignKey(FontStyle, on_delete=models.PROTECT, null=True, blank=True, related_name='map_styles')
# 	enabled = models.BooleanField(default=True)
# 	class Meta:
# 		ordering = ['font', 'style']
# 	def __str__(self):
# 		return self.font.font_name


## Whisper supported languages
# https://whisper-api.com/docs/languages

## List of language native names
# https://www.greencrescent.com/languages

## ISO 639
# https://www.loc.gov/standards/iso639-2/php/code_list.php

## Language native names
# https://www.omniglot.com/language/names.htm


class Language(models.Model):
	""" 
	For any app models containing a language field. 
	The transcribe, en_to_foreign, foreign_to_en, and foreign_to_foreign fields are used for the translation language drop-downs.
	Disabled languages are not be available for use.
	"""
	# class TranslationModel(models.TextChoices):
	# 	ARGOS_MODEL = 'Argos'
	# 	WHISPER_MODEL = 'Whisper'
	
	language_name = models.CharField(max_length=64, null=False, blank=False, help_text='The language name in English.')  # English, French
	language_name_native = models.CharField(max_length=64, null=True, blank=True, help_text='The language name in its native language.')  # Francais
	language_code = models.CharField(max_length=8, null=False, blank=False, unique=True, help_text='The two or three digit language code as per ISO-639-1.')  # en, fr, etc.
	font = models.ForeignKey(Font, on_delete=models.PROTECT, null=True, blank=True, related_name='font_names', help_text='The font used for burned captions.')
	rtl = models.BooleanField(default=False, help_text='Language written from right to left.')
	transcribe = models.BooleanField(default=False, help_text='Transcribe with Whisper.')
	en_to_foreign = models.BooleanField(default=False, help_text='Translate English to this Foreign language.')
	foreign_to_en = models.BooleanField(default=False, help_text='Translate this Foreign language to English.')
	foreign_to_foreign = models.BooleanField(default=False, help_text='Translate this Foreign language to another Foreign language.')
	# en_to_foreign_model = models.CharField(max_length=32, choices=TranslationModel.choices, default=TranslationModel.ARGOS_MODEL, help_text='The translation models to use for Foreign to English translation.')
	# foreign_to_en_model = models.CharField(max_length=32, choices=TranslationModel.choices, default=TranslationModel.ARGOS_MODEL, help_text='The translation models to use for English to Foreign translation.')
	# f_to_f_model = models.CharField(max_length=32, choices=TranslationModel.choices, default=TranslationModel.ARGOS_MODEL, help_text='The translation models to use for Foreign to Foreign translation.')
	dub = models.BooleanField(default=False, help_text='Audio dubbing/voiceover supported for this language.')
	script = models.CharField(max_length=50, default='', null=True, blank=True, help_text='The script for the language.')
	locale = models.CharField(max_length=20, default='', null=True, blank=True, help_text='The locale for the language.')
	notes = models.TextField(default='', null=True, blank=True, help_text='Notes about the transcription and translation issues with the language models.')
	enabled = models.BooleanField(default=True)

	def get_absolute_url(self):
		return reverse('language-list')
	class Meta:
		ordering = ['language_name']
	def __str__(self):
		return f"{self.language_name} ({self.language_code.upper()})"


class LanguageFontUser(models.Model):
	"""
	Per-user subtitle font override for a language.
	Defaults to system Language.font when unset.
	"""
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='language_fonts')
	language = models.ForeignKey(Language, on_delete=models.PROTECT, related_name='user_fonts')
	font = models.ForeignKey(Font, on_delete=models.PROTECT, related_name='language_font_users')
	font_style = models.ForeignKey(FontStyle, on_delete=models.PROTECT, null=True, blank=True, related_name='language_font_style_users')
	font_size = models.IntegerField(default=24, null=False, blank=False, help_text='The subtitle font size in points.')

	class Meta:
		ordering = ['language__language_name']
		constraints = [
			models.UniqueConstraint(fields=['owner', 'language'], name='unique_language_user'),
		]

	def __str__(self):
		return f"{self.owner}, {self.language}, {self.font}, {self.font_size}"
