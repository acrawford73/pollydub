from django.contrib import admin

from .models import ContentType
from .models import Media, MediaStatus, MediaFormat


@admin.register(ContentType)
class ContentTypeAdmin(admin.ModelAdmin):
	list_display = ['content']
	search_fields = ['content']
	readonly_fields = ['id']
	class Meta:
		model = ContentType


@admin.register(Media)
class MediaAdmin(admin.ModelAdmin):
	list_display = ['title', 'media_type', 'original_language', 'status', 'created_at']
	search_fields = ['title', 'owner__email', 'last_error']
	list_filter = ['status', 'media_type', 'original_language', 'owner__email']
	readonly_fields = ['id', 'owner', 'media_file', 'file_name', 'file_size', 
		'audio_file', 'media_type', 'metadata', 'checksum_sha256',
		'last_error', 'created_at', 'updated_at']
	class Meta:
		model = Media


@admin.register(MediaStatus)
class MediaStatusAdmin(admin.ModelAdmin):
	list_display = ['status']
	readonly_fields = ['id']
	class Meta:
		model = MediaStatus


@admin.register(MediaFormat)
class MediaFormatAdmin(admin.ModelAdmin):
	list_display = ['media_format', 'media_extension', 'media_format_name', 'media_type']
	search_fields = ['media_format', 'media_format_name']
	list_filter = ['media_type']
	readonly_fields = ['id']
	class Meta:
		model = MediaFormat
