from django.core.management.base import BaseCommand

from files.models import Media


BULK_UPDATE_SIZE = 500


class Command(BaseCommand):
	"""
	One-time backfill of metadata['orientation'] from stored width/height.
	Commands:
	python manage.py backfill_media_orientation
	python manage.py backfill_media_orientation --dry-run
	python manage.py backfill_media_orientation --force
	"""
	help = 'Backfill metadata orientation on Media records from width and height.'

	def add_arguments(self, parser):
		parser.add_argument(
			'--dry-run',
			action='store_true',
			help='Report changes without writing to the database.',
		)
		parser.add_argument(
			'--force',
			action='store_true',
			help='Recalculate orientation even when already set.',
		)

	def handle(self, *args, **options):
		dry_run = options['dry_run']
		force = options['force']

		queryset = Media.objects.filter(metadata__has_keys=['width', 'height'])

		scanned = 0
		updated = 0
		skipped_existing = 0
		skipped_invalid = 0
		to_update = []

		for media in queryset.iterator(chunk_size=BULK_UPDATE_SIZE):
			scanned += 1
			metadata = media.metadata or {}

			if metadata.get('orientation') and not force:
				skipped_existing += 1
				continue

			try:
				width = int(metadata.get('width', 0))
				height = int(metadata.get('height', 0))
			except (TypeError, ValueError):
				self.stdout.write(self.style.WARNING(f"Skipping {media.id}: invalid width/height in metadata"))
				skipped_invalid += 1
				continue

			if width <= 0 or height <= 0:
				self.stdout.write(self.style.WARNING(f"Skipping {media.id}: width={width}, height={height}"))
				skipped_invalid += 1
				continue

			if width < height:
				orientation = Media.Orientation.PORTRAIT
			elif width > height:
				orientation = Media.Orientation.LANDSCAPE
			else:
				orientation = Media.Orientation.SQUARE

			if dry_run:
				self.stdout.write(f"[dry-run] {media.id}: {width}x{height} -> {orientation}")
				updated += 1
				continue

			metadata['orientation'] = orientation
			media.metadata = metadata
			to_update.append(media)
			updated += 1

			if len(to_update) >= BULK_UPDATE_SIZE:
				Media.objects.bulk_update(to_update, ['metadata'])
				to_update = []

		if to_update and not dry_run:
			Media.objects.bulk_update(to_update, ['metadata'])

		prefix = '[dry-run] ' if dry_run else ''
		self.stdout.write(
			f"{prefix}Scanned: {scanned}, updated: {updated}, "
			f"skipped (existing): {skipped_existing}, skipped (invalid): {skipped_invalid}"
		)
