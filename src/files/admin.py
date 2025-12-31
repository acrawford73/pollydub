from django.contrib import admin
from .models import Media
from .models import MediaFormat


@admin.register(Media)
class MediaAdmin(admin.ModelAdmin):
	list_display = ['title', 'media_type', 'original_language', 'created', 'status']
	search_fields = ['file_name', 'last_error']
	list_filter = ['status', 'media_type', 'original_language']
	readonly_fields = ['id', 'media_file', 'file_name', 'file_size', 
		'audio_file', 'media_type', 'metadata', 'checksum_sha256',
		'status', 'last_error', 'created', 'updated']
	class Meta:
		model = Media


@admin.register(MediaFormat)
class MediaFormatAdmin(admin.ModelAdmin):
	list_display = ['media_format', 'media_extension', 'media_format_name', 'media_type']
	search_fields = ['media_format', 'media_format_name']
	list_filter = ['media_type']
	readonly_fields = ['id']
	class Meta:
		model = MediaFormat
