from django.contrib import admin
from .models import Encode, EncodeProfile, CaptionType, STTMode


@admin.register(Encode)
class EncodeAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'status', 'owner__email', 'created_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'stt_type', 'caption_type', 'owner__email']
	readonly_fields = ['id', 'owner', 'media', 'target_language', 'stt_type', 'caption_type', 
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


@admin.register(CaptionType)
class CaptionTypeAdmin(admin.ModelAdmin):
	list_display = ['name']
	readonly_fields = ['id']
	class Meta:
		model = CaptionType


@admin.register(STTMode)
class STTModeAdmin(admin.ModelAdmin):
	list_display = ['name']
	readonly_fields = ['id']
	class Meta:
		model = STTMode
