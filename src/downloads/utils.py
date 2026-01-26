import tldextract
import logging
import tldextract

from downloads.models import DownloadPlatform

logger = logging.getLogger('downloads')


def determine_platform(download_url):
	"""Determine the platform the media is being downloaded from."""
	try:
		platforms = DownloadPlatform.objects.filter(enabled=True)
	except Exception as e:
		logger.error("Platforms query failed: error=%s", e)
		raise ValueError(f"Platforms query failed: error={e}")
	
	ext = tldextract.extract(download_url)
	domain = f"{ext.domain}".strip()

	for platform in platforms:
		if platform.platform_name == domain:
			return platform.platform_name
	
	return None
