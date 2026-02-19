from django.db import models


class LoggerConfig(models.Model):
	class LogLevel(models.TextChoices):
		"""
		DEBUG: Low level system information for debugging purposes
		INFO: General system information
		WARNING: Information describing a minor problem that has occurred.
		ERROR: Information describing a major problem that has occurred.
		CRITICAL: Information describing a critical problem that has occurred.
		"""
		DEBUG = 'DEBUG'
		INFO = 'INFO'
		WARNING = 'WARNING'
		ERROR = 'ERROR'
		CRITICAL = 'CRITICAL'

	name = models.CharField(max_length=255, unique=True)
	level = models.CharField(max_length=20, choices=LogLevel.choices, default=LogLevel.INFO)

	def __str__(self):
		return f"{self.name} -> {self.level}"
