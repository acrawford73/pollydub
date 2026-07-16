import logging

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

logger = logging.getLogger('custom_auth')

User = get_user_model()


class Command(BaseCommand):
	"""
	Revoke API access for users whose API key expiry date has passed.
	Commands:
	python manage.py revoke_expired_api_keys
	python manage.py revoke_expired_api_keys --dry-run
	"""
	help = 'Clear expired API keys from user accounts.'

	def add_arguments(self, parser):
		parser.add_argument(
			'--dry-run',
			action='store_true',
			help='Report which users would be revoked without modifying data.',
		)

	def handle(self, *args, **options):
		dry_run = options['dry_run']
		now = timezone.now()
		expired_users = User.objects.filter(
			api_key__isnull=False,
		).exclude(api_key='').filter(
			api_key_expires_at__lte=now,
		)

		try:
			if dry_run:
				count = expired_users.count()
				emails = list(expired_users.values_list('email', flat=True))
				self.stdout.write(self.style.WARNING(
					f"[dry-run] Would revoke API access for {count} user(s)."
				))
				for email in emails:
					self.stdout.write(f"  - {email}")
				return

			revoked_count = 0
			for user in expired_users:
				user.revoke_api_access()
				logger.info(f"Revoked expired API access: user={user.email}")
				revoked_count += 1

			self.stdout.write(self.style.SUCCESS(
				f"Revoked API access for {revoked_count} user(s)."
			))
		except Exception as e:
			self.stdout.write(self.style.ERROR(f"Failed to revoke expired API keys: {e}"))
			raise
