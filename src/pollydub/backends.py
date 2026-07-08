from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage

# https://django-storages.readthedocs.io/en/latest/backends/amazon-S3.html
# https://django-storages.readthedocs.io/en/latest/backends/s3_compatible/digital-ocean-spaces.html


class SpacesBaseStorage(S3Boto3Storage):
	"""
	Base storage for DigitalOcean Spaces or any S3 compatible storage.
	It accepts bucket_name and location from Django STORAGES OPTIONS.
	"""
	def __init__(self, *args, **kwargs):
		# Allow STORAGES to pass bucket_name and location in
		bucket_name = kwargs.pop("bucket_name", None)
		location = kwargs.pop("location", "")

		if bucket_name is None:
			bucket_name = getattr(settings, "AWS_STORAGE_BUCKET_NAME", None)

		kwargs.setdefault("bucket_name", bucket_name)
		kwargs.setdefault("location", location)

		# Match settings values
		kwargs.setdefault("endpoint_url", getattr(settings, "AWS_S3_ENDPOINT_URL", None))
		kwargs.setdefault("region_name", getattr(settings, "AWS_S3_REGION_NAME", None))

		# Settings use AWS_DEFAULT_ACL = 'private' in production
		kwargs.setdefault("default_acl", getattr(settings, "AWS_DEFAULT_ACL", "private"))

		if getattr(settings, "CDN_CUSTOM_DOMAIN", None):
			kwargs.setdefault("custom_domain", settings.CDN_CUSTOM_DOMAIN)
			
		super().__init__(*args, **kwargs)


class StaticStorage(SpacesBaseStorage):
	"""
	Static files on DigitalOcean Spaces (public read).
	Manifest hashing is disabled: vendor CSS (Bootstrap, admin, DRF) does not
	converge under ManifestFilesMixin during collectstatic to S3.
	"""
	def __init__(self, *args, **kwargs):
		# Public read is allowed for static files
		kwargs.setdefault("default_acl", "public-read")
		# Fallback if STORAGES did not pass location
		kwargs.setdefault("location", "static")
		super().__init__(*args, **kwargs)


class MediaStorage(SpacesBaseStorage):
	"""
	User uploads. Public read is allowed for media files,
	but settings use private, so we let settings win.
	"""
	def __init__(self, *args, **kwargs):
		kwargs.setdefault("location", "media")
		super().__init__(*args, **kwargs)


class PrivateMediaStorage(SpacesBaseStorage):
	"""
	For files that must not be public.
	"""
	def __init__(self, *args, **kwargs):
		kwargs.setdefault("location", "private")
		kwargs.setdefault("default_acl", "private")
		super().__init__(*args, **kwargs)
