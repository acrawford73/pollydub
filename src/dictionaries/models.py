from django.db import models
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation

from languages.models import Language


class Dictionary(models.Model):
	""" 
	The Dictionary model stores replacement text for mis-transcribed words & phrases. 
	If a word or phrase is transcribed incorrectly, it will likely do it again, unless there it's corrected.
	The system will use this model to replace text from a transcription or translation, for any user.
	As words & phrases are added, the model fixture (dictionary.json) should be updated often and added to the project.
	"""
	phrase = models.CharField(default="", max_length=64, null=False, blank=False)
	replacement = models.CharField(default="", max_length=64, null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='dictionary_languages')

	class Meta:
		ordering = ['phrase']
	def __str__(self):
		return self.phrase


class DictionaryUser(models.Model):
	""" 
	The DictionaryUser model is the same as the Dictionary model, but specific to a user's personalized dictionary of replacement words.
	"""
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='user_dictionaries')
	phrase = models.CharField(default="", max_length=64, null=False, blank=False)
	replacement = models.CharField(default="", max_length=64, null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='user_dictionary_languages')

	class Meta:
		ordering = ['phrase']
	def __str__(self):
		return self.phrase


class Interjection(models.Model):
	item = models.CharField(max_length=32, default="", null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='interjection_languages')
	class Meta:
		ordering = ['item']
	def __str__(self):
		return self.item


class NoBreakAfter(models.Model):
	item = models.CharField(max_length=32, default="", null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='nobreakafter_languages')
	class Meta:
		ordering = ['item']
	def __str__(self):
		return self.item


class Conjunction(models.Model):
	item = models.CharField(max_length=32, default="", null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='conjunction_languages')
	class Meta:
		ordering = ['item']
	def __str__(self):
		return self.item
