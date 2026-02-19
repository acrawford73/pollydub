import logging
from django.core.management.base import BaseCommand

class Command(BaseCommand):
	"""
	Command to dynamically change log level for a logger.
	Example:
	python manage.py setloglevel core DEBUG
	"""
	help = "Dynamically change log level for a logger"

	def add_arguments(self, parser):
		parser.add_argument("logger_name", type=str)
		parser.add_argument("level", type=str)

	def handle(self, *args, **options):
		logger_name = options["logger_name"]
		level_name = options["level"].upper()

		logger = logging.getLogger(logger_name)

		if not hasattr(logging, level_name):
			self.stdout.write(self.style.ERROR("Invalid log level"))
			return

		level = getattr(logging, level_name)
		logger.setLevel(level)

		self.stdout.write(
			self.style.SUCCESS(
				f"Logger '{logger_name}' set to {level_name}"
			)
		)
