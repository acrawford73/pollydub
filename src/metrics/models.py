import datetime

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Index
from django.urls import reverse
from django.utils import timezone
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation
from django.conf import settings

from files.models import Media



class MetricApp(models.Model):
	"""
	Model for the applications supported in this project.
	Provides Metric model with applications names.
	"""
	app_name = models.CharField(max_length=64, default='', null=False, blank=False)
	class Meta:
		ordering = ['app_name']
	def __str__(self):
		return self.id


class MetricType(models.Model):
	"""
	Model for metric type.
	Provides Metric model the types of metric for analytics.
	"""
	type_name = models.CharField(max_length=64, default='', null=False, blank=False)
	class Meta:
		ordering = ['metric_type']
	def __str__(self):
		return self.id


class Metric(models.Model):
	""" Model for user activity aka analytics. """
	metric_app = models.ForeignKey(MetricApp, on_delete=models.PROTECT, null=False, blank=False)
	metric_type = models.ForeignKey(MetricType, on_delete=models.PROTECT, null=False, blank=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='owner_metrics')

	# Data
	metric_title = models.CharField(max_length=255, default='', null=False, blank=False)
	metric_value = models.IntegerField(default=0, null=False, blank=False)
	metric_metadata = models.JSONField(default=dict, blank=True)
	metric_status = models.CharField(max_length=32, choices=Status.choices, default=Status.ACTIVE)

	created_at = models.DateTimeField(auto_now_add=True)
	class Meta:
		ordering = ['-created_at']
		indexes = [
			Index(fields=['metric_app', 'metric_type', 'owner']),
			Index(fields=['-created_at']),
		]
	def __str__(self):
		return self.id
