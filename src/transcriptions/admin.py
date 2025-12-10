from django.contrib import admin
from .models import Transcription


@admin.register(Transcription)
class TranscriptionAdmin(admin.ModelAdmin):
	list_display = ['id', 'media__title', 'owner__email', 'original_language', 'created_at', 'status']
	list_filter = ['original_language', 'status']
	readonly_fields = ['id', 'media', 'owner', 'original_language', 'created_at', 
		'updated_at', 'started_at', 'finished_at', 'runtime','status', 'last_error']
	class Meta:
		model = Transcription
