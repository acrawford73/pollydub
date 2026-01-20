import datetime

from django.contrib.auth.models import User
from django.db import models
from django.db.models import Index
from django.urls import reverse
from django.utils import timezone
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation



class MetricApp(models.Model):
	app_name = models.CharField(max_length=64, default='', null=False, blank=False)
	class Meta:
		ordering = ['app_name']
	def __str__(self):
		return self.id


class MetricType(models.Model):
	metric_type = models.CharField(max_length=64, default='', null=False, blank=False)
	class Meta:
		ordering = ['metric_type']
	def __str__(self):
		return self.id


class Metric(models.Model):
	metric_app = models.ForeignKey(MetricApp, on_delete=models.PROTECT, null=False, blank=False)
	metric_type = models.ForeignKey(MetricType, on_delete=models.PROTECT, null=False, blank=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='owner_metrics')
	# ?
	created = models.DateTimeField(auto_now_add=True)
	class Meta:
		ordering = ['-id']
	def __str__(self):
		return self.id