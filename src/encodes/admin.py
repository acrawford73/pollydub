from django.contrib import admin
from .models import Encode, EncodeProfile, EncodeMultiSubLanguage


@admin.register(Encode)
class EncodeAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'status', 'target_language', 'subtitle_type', 'is_dubbed', 'created_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'stt_type', 'subtitle_type', 'is_dubbed', 'dub_type']
	readonly_fields = ['id', 'owner', 'media', 'target_language', 'stt_type', 'subtitle_type', 'is_dubbed', 'dub_type',
		'encode_file', 'encode_profile', 'metadata', 'checksum_sha256', 'started_at', 'finished_at',
		'runtime', 'created_at', 'updated_at', 'last_error']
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


@admin.register(EncodeMultiSubLanguage)
class EncodeMultiSubLanguageAdmin(admin.ModelAdmin):
	list_display = ['encode__media__title', 'target_language']
	search_fields = ['encode__media__title']
	list_filter = ['target_language']
	readonly_fields = ['id', 'encode', 'target_language']
	class Meta:
		model = EncodeMultiSubLanguage
