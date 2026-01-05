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
	Supported system Fonts for captions burn-in.
	These fonts must be installed under /home/user/.fonts/
	"""
	font_name = models.CharField(max_length=50, default="", null=False, blank=False)
	style = models.ForeignKey(FontStyle, on_delete=models.PROTECT, null=True, blank=True, related_name='fonts')
	enabled = models.BooleanField(default=True)

	class Meta:
		ordering = ['font_name']
	def __str__(self):
		return self.font_name


class FontMap(models.Model):
	""" 
	Supported fonts and styles.
	"""
	font = models.ForeignKey(Font, on_delete=models.PROTECT, null=True, blank=True, related_name='map_fonts')
	style = models.ForeignKey(FontStyle, on_delete=models.PROTECT, null=True, blank=True, related_name='map_styles')
	enabled = models.BooleanField(default=True)
	class Meta:
		ordering = ['font', 'style']
	def __str__(self):
		return self.font.font_name


class Voice(models.Model):
	""" Voice models for dubbing """
	voice_name = models.CharField(max_length=50, default="", null=False, blank=False)
	voice_model = models.CharField(max_length=50, default="", null=True, blank=True)
	enabled = models.BooleanField(default=True)

	class Meta:
		ordering = ['voice_name']
	def __str__(self):
		return f"{self.voice_name} - {self.voice_model}"


class Language(models.Model):
	""" For any app models containing a language field. """
	language_name = models.CharField(max_length=64, null=False, blank=False)  # English, French
	language_code = models.CharField(max_length=8, null=False, blank=False, unique=True)  # en, fr, etc.
	font = models.ForeignKey(Font, on_delete=models.PROTECT, null=True, blank=True, related_name='font_names', help_text='The font used for burned captions.')
	voice = models.ForeignKey(Voice, on_delete=models.PROTECT, null=True, blank=True, related_name='voice_names')
	original_supported = models.BooleanField(default=False, help_text='Original detected language that can be translated from.')
	enabled = models.BooleanField(default=True)

	def get_absolute_url(self):
		return reverse('language-list')
	class Meta:
		ordering = ['language_name']
	def __str__(self):
		# return str(self.language_name)
		return f"{self.language_name} - {self.language_code.upper()}"
