import boto3
from datetime import datetime, timedelta, timezone
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
	'''
	Usage:
	python manage.py cleanup_incomplete_uploads --hours 6
	or
	python manage.py cleanup_incomplete_uploads --hours $UPLOAD_CLEANUP_HOURS
	Automate with Cron:
	0 */6 * * * /path/to/venv/bin/python /path/to/project/manage.py cleanup_incomplete_uploads --hours $UPLOAD_CLEANUP_HOURS >> /var/log/django_upload_cleanup.log 2>&1
	'''
	help = "Abort incomplete multipart uploads older than X hours on DigitalOcean Spaces."

	def add_arguments(self, parser):
		parser.add_argument(
			"--hours",
			type=int,
			default=24,
			help="Age threshold (in hours) for incomplete uploads. Default: 24 hours.",
		)

	def handle(self, *args, **options):
		hours = options["hours"]
		cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)

		s3_client = boto3.client(
			"s3",
			region_name=settings.AWS_S3_REGION_NAME,
			endpoint_url=settings.AWS_S3_ENDPOINT_URL,
			aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
			aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
		)

		self.stdout.write(f"Checking for incomplete uploads older than {hours} hours...")
		aborted = 0

		paginator = s3_client.get_paginator("list_multipart_uploads")
		try:
			for page in paginator.paginate(Bucket=settings.AWS_STORAGE_BUCKET_NAME):
				for upload in page.get("Uploads", []):
					key = upload["Key"]
					initiated = upload["Initiated"]
					if initiated < cutoff:
						s3_client.abort_multipart_upload(
							Bucket=settings.AWS_STORAGE_BUCKET_NAME,
							Key=key,
							UploadId=upload["UploadId"],
						)
						aborted += 1
						self.stdout.write(f"Aborted: {key}")
		except s3_client.exceptions.NoSuchUpload:
			pass

		if aborted == 0:
			self.stdout.write("No old incomplete uploads found.")
		else:
			self.stdout.write(self.style.SUCCESS(f"Aborted {aborted} incomplete uploads."))

