from django.contrib import admin
from .models import Encode, EncodeProfile


@admin.register(Encode)
class EncodeAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'subtitle_type', 'status', 'created_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'stt_type', 'subtitle_type', 'owner__email']
	readonly_fields = ['id', 'owner', 'media', 'target_language', 'stt_type', 'subtitle_type', 'dub_type', 'multisub_languages',
		'encode_file', 'encode_profile', 'metadata', 'checksum_sha256', 'started_at', 'finished_at',
		'runtime', 'created_at', 'updated_at', 'status', 'last_error']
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
