from django.db import models


class LoggerConfig(models.Model):
	name = models.CharField(max_length=255, unique=True)
	level = models.CharField(max_length=20)

	def __str__(self):
		return f"{self.name} -> {self.level}"
