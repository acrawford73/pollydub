from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django_celery_results.models import GroupResult, TaskResult


class Command(BaseCommand):
	"""
	Clean up task results older than configurable days (30 days default).
	Commands:
	python manage.py cleanup_task_results                # 30 days
	python manage.py cleanup_task_results --days 14      # custom window
	python manage.py cleanup_task_results --dry-run      # preview only
	"""
	help = 'Delete django_celery_results entries older than N days (default 30).'

	def add_arguments(self, parser):
		parser.add_argument(
			'--days',
			type=int,
			default=30,
			help='Age threshold in days. Entries with date_done older than this are removed. Defaults to 30.',
		)
		parser.add_argument(
			'--dry-run',
			action='store_true',
			help='Report how many entries would be deleted without actually deleting.',
		)

	def handle(self, *args, **options):
		days = options['days']
		dry_run = options['dry_run']

		if days < 0:
			self.stdout.write(self.style.ERROR(f"Invalid --days value: {days}. Must be >= 0."))
			return

		cutoff = timezone.now() - timedelta(days=days)
		task_qs = TaskResult.objects.filter(date_done__lt=cutoff)
		group_qs = GroupResult.objects.filter(date_done__lt=cutoff)

		try:
			if dry_run:
				task_count = task_qs.count()
				group_count = group_qs.count()
				self.stdout.write(self.style.WARNING(
					f"[dry-run] Would delete {task_count} TaskResult and {group_count} GroupResult "
					f"entries older than {cutoff.isoformat()} ({days} days)."
				))
				return

			task_deleted, _ = task_qs.delete()
			group_deleted, _ = group_qs.delete()
			self.stdout.write(self.style.SUCCESS(
				f"Deleted {task_deleted} TaskResult and {group_deleted} GroupResult "
				f"entries older than {cutoff.isoformat()} ({days} days)."
			))
		except Exception as e:
			self.stdout.write(self.style.ERROR(f"Failed to clean up celery task results: {e}"))
			raise
