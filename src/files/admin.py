from django.contrib import admin
from .models import Media
from .models import MediaFormat #VideoFormat, AudioFormat


@admin.register(Media)
class MediaAdmin(admin.ModelAdmin):
	list_display = ['title', 'is_video', 'original_language', 'created', 'status']
	search_fields = ['file_name', 'last_error']
	list_filter = ['status', 'is_video', 'original_language']
	readonly_fields = ['id', 'media_file', 'file_name', 'file_size', 
		'audio_file', 'is_video', 'metadata', 'checksum_sha256',
		'status', 'last_error', 'created', 'updated']
	class Meta:
		model = Media


@admin.register(MediaFormat)
class MediaFormatAdmin(admin.ModelAdmin):
	list_display = ['media_format', 'media_format_name', 'is_video']
	search_fields = ['media_format', 'media_format_name']
	list_filter = ['is_video']
	readonly_fields = ['id']
	class Meta:
		model = MediaFormat


# @admin.register(VideoFormat)
# class VideoFormatAdmin(admin.ModelAdmin):
# 	list_display = ['video_format', 'video_format_name']
# 	search_fields = ['video_format', 'video_format_name']
# 	readonly_fields = ['id']
# 	class Meta:
# 		model = VideoFormat


# @admin.register(AudioFormat)
# class AudioFormatAdmin(admin.ModelAdmin):
# 	list_display = ['audio_format', 'audio_format_name']
# 	search_fields = ['audio_format', 'audio_format_name']
# 	readonly_fields = ['id']
# 	class Meta:
# 		model = AudioFormat
