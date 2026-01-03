from django.contrib import admin
from .models import Transcription #, TranscriptionSegment


@admin.register(Transcription)
class TranscriptionAdmin(admin.ModelAdmin):
	list_display = ['id', 'media__title', 'owner__email', 'original_language', 'created_at', 'status']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'original_language']
	readonly_fields = ['id', 'media', 'owner', 'original_language', 'created_at', 
		'updated_at', 'started_at', 'finished_at', 'runtime', 'status', 'last_error']
	class Meta:
		model = Transcription
		ordering = ['-created_at']


# @admin.register(TranscriptionSegment)
# class TranscriptionSegmentAdmin(admin.ModelAdmin):
# 	list_display = ['id', 'transcription__media__title', 'transcription__owner__email']
# 	list_filter = ['transcription__original_language', 'transcription__status']
# 	readonly_fields = ['id', 'transcription', 'idx', 'start', 'end', 'confidence']
# 	class Meta:
# 		model = TranscriptionSegment
# 		ordering =['id']

