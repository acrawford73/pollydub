from django.db import models


class LoggerConfig(models.Model):
	class LogLevel(models.TextChoices):
		"""
		DEBUG:		Low level system information for debugging purposes
		INFO:		General system information
		WARNING:	Minor problem
		ERROR:		Major problem
		CRITICAL:	Critical problem
		"""
		DEBUG = 'DEBUG'
		INFO = 'INFO'
		WARNING = 'WARNING'
		ERROR = 'ERROR'
		CRITICAL = 'CRITICAL'

	id = models.SmallAutoField(primary_key=True)
	name = models.CharField(max_length=255, unique=True, help_text="Django application name")
	level = models.CharField(max_length=20, choices=LogLevel.choices, default=LogLevel.INFO, help_text="Log Level")

	class Meta:
		ordering = ['name']
		verbose_name = 'Log Level'
		verbose_name_plural = 'Log Levels'
	
	def __str__(self):
		return f"{self.name} -> {self.level}"
