from django.db import models
from django.conf import settings
from django.db.models import Index
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.auth.models import User

from languages.models import Language


class SearchHistory(models.Model):
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
	query = models.CharField(max_length=255, null=False, blank=False)
	case_sensitive = models.BooleanField(default=False)
	whole_word = models.BooleanField(default=False)
	language = models.ForeignKey(Language, on_delete=models.CASCADE)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['-created_at']
		indexes = [
			Index(fields=['query']),
			Index(fields=['-created_at']),
		]
	def __str__(self):
		return self.query
