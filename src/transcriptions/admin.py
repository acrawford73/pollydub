from django.contrib import admin
from .models import Transcription, AlignmentModel


@admin.register(Transcription)
class TranscriptionAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'status', 'original_language', 'owner__email', 'created_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'original_language']
	readonly_fields = ['id', 'media', 'owner', 'original_language', 'created_at', 
		'updated_at', 'started_at', 'finished_at', 'runtime', 'last_error']
	class Meta:
		model = Transcription
		ordering = ['-created_at']


@admin.register(AlignmentModel)
class AlignmentModelAdmin(admin.ModelAdmin):
	list_display = ['model_name', 'model_language']
	search_fields = ['model_name']
	readonly_fields = ['id']
	class Meta:
		model = AlignmentModel
		ordering = ['model_language']
