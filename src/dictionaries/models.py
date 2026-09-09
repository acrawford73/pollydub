from django.db import models
from django.db.models import Index
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation

from languages.models import Language


class Dictionary(models.Model):
	""" 
	The Dictionary model stores replacement text for repeat mis-transcribed words & phrases. 
	If a word or phrase is transcribed incorrectly, it will likely do it again, unless there it's corrected.
	The system will use this model to replace text from a transcription or translation, for any user.
	As words & phrases are added, the model fixture (dictionary.json) should be updated often and added to the project.
	"""
	phrase = models.CharField(default="", max_length=64, null=False, blank=False)
	replacement = models.CharField(default="", max_length=64, null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='dictionary_languages')

	class Meta:
		ordering = ['phrase']
		verbose_name_plural = 'Site Dictionary'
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
		verbose_name_plural = 'User Dictionary'
		indexes = [
			Index(fields=['owner', 'language']),
		]
	def __str__(self):
		return self.phrase


class Conjunction(models.Model):
	""" The Conjunction model is used to store conjunctions. """
	item = models.CharField(max_length=32, default="", null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='conjunction_languages')
	class Meta:
		ordering = ['language__language_name', 'item']
	def __str__(self):
		return self.item


class NoBreakAfter(models.Model):
	""" The NoBreakAfter model is used to store words that should not break the subtitle text after that word. """
	item = models.CharField(max_length=32, default="", null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='nobreakafter_languages')
	class Meta:
		ordering = ['language__language_name', 'item']
	def __str__(self):
		return self.item


class Interjection(models.Model):
	""" The Interjection model is used to store interjection words. """
	item = models.CharField(max_length=32, default="", null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='interjection_languages')
	class Meta:
		ordering = ['language__language_name', 'item']
	def __str__(self):
		return self.item


class ProfanityPhrase(models.Model):
	""" The Profanity model is used to store profanity phrases. """
	phrase = models.CharField(max_length=50, default="", null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='profanity_languages')
	class Meta:
		ordering = ['language__language_name', 'phrase']
	def __str__(self):
		return self.phrase


class ProfanityFilter(models.Model):
	""" The ProfanityFilter model is used to store the type of profanity filter to use.	"""
	filter_type = models.CharField(max_length=50, default="", null=False, blank=False)
	description = models.TextField(default="", null=True, blank=True)
	class Meta:
		ordering = ['filter_type']
	def __str__(self):
		return self.filter_type


class NameCase(models.Model):
	""" The NameCase model is used to store the special casing of names by language. """
	name = models.CharField(max_length=100, default="", null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='namecase_languages')
	class Meta:
		ordering = ['language__language_name', 'name']
	def __str__(self):
		return self.name


class Abbreviation(models.Model):
	""" The Abbreviation model is used to store abbreviations that must not be broken up into multiple lines. """
	name = models.CharField(max_length=32, default="", null=False, blank=False)
	language = models.ForeignKey(Language, on_delete=models.PROTECT, null=True, blank=True, related_name='abbreviation_languages')
	class Meta:
		ordering = ['language__language_name', 'name']
	def __str__(self):
		return self.name
		