from django.contrib import admin
from .models import Encode, EncodeProfile


@admin.register(Encode)
class EncodeAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'status', 'owner__email', 'created_at', 'finished_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'owner__email']
	readonly_fields = ['id', 'owner', 'media', 'encode_file_path', 'encode_profile', 'metadata', 
		'checksum_sha256', 'created_at', 'started_at', 'finished_at', 'runtime', 'status', 'last_error']
	class Meta:
		model = Encode


@admin.register(EncodeProfile)
class EncodeProfileAdmin(admin.ModelAdmin):
	list_display = ['profile_name', 'extension', 'resolution', 'codec', 'enabled']
	search_fields = ['profile_name']
	list_filter = ['extension', 'resolution', 'codec', 'enabled']
	readonly_fields = ['id', 'extension']
	class Meta:
		model = EncodeProfile