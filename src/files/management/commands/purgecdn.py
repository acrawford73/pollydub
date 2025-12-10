from django.core.management.base import BaseCommand
import os
import requests
from django.conf import settings


class Command(BaseCommand):
	help = "Purge CDN cache after static collection"

	def handle(self, *args, **options):
		cdn_provider = settings.CDN_PROVIDER.lower()
		if cdn_provider == 'digitalocean':
			self.purge_digitalocean()
		elif cdn_provider == 'cloudflare':
			self.purge_cloudflare()
		else:
			self.stdout.write(self.style.WARNING('Unknown CDN provider, skipping purge.'))

	def purge_digitalocean(self):
		endpoint = f"https://api.digitalocean.com/v2/cdn/endpoints/{settings.DO_SPACES_CDN_ENDPOINT_URL}/cache"
		headers = {
			"Authorization": f"Bearer {settings.DO_API_TOKEN}",
			"Content-Type": "application/json",
		}
		resp = requests.delete(endpoint, headers=headers)
		if resp.status_code == 204:
			self.stdout.write(self.style.SUCCESS("DigitalOcean CDN cache purged successfully."))
		else:
			self.stdout.write(self.style.ERROR(f"Failed to purge DigitalOcean CDN: {resp.text}"))

	def purge_cloudflare(self):
		zone_id = settings.CF_ZONE_ID
		api_token = settings.CF_API_TOKEN
		endpoint = f"https://api.cloudflare.com/client/v4/zones/{zone_id}/purge_cache"
		headers = {
			"Authorization": f"Bearer {api_token}",
			"Content-Type": "application/json",
		}
		data = {"purge_everything": True}
		resp = requests.post(endpoint, headers=headers, json=data)
		if resp.status_code == 200 and resp.json().get('success'):
			self.stdout.write(self.style.SUCCESS("Cloudflare cache purged successfully."))
		else:
			self.stdout.write(self.style.ERROR(f"Failed to purge Cloudflare cache: {resp.text}"))
