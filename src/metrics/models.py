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
from django.contrib.postgres.indexes import GinIndex



class MetricApp(models.Model):
	"""
	Model for the applications supported in this project.
	Provides Metric model with applications names.
	"""
	id = models.SmallAutoField(primary_key=True)
	app_name = models.CharField(max_length=100, default='', null=False, blank=False)
	class Meta:
		ordering = ['app_name']
	def __str__(self):
		return str(self.id)


class MetricType(models.Model):
	"""
	Model for metric type.
	Provides Metric model the types of metric for analytics.
	"""
	id = models.SmallAutoField(primary_key=True)
	type_name = models.CharField(max_length=100, default='', null=False, blank=False)
	class Meta:
		ordering = ['type_name']
	def __str__(self):
		return str(self.id)


class Metric(models.Model):
	""" Model for site activity for analytics. """
	metric_app = models.ForeignKey(MetricApp, on_delete=models.PROTECT, null=False, blank=False)
	metric_type = models.ForeignKey(MetricType, on_delete=models.PROTECT, null=False, blank=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='metrics')
	metadata = models.JSONField(default=dict, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	class Meta:
		ordering = ['-created_at']
		indexes = [
			Index(fields=['metric_app', 'metric_type', 'owner']),
			Index(fields=['-created_at']),
			GinIndex(fields=['metadata']),
		]
	def __str__(self):
		return str(self.id)
