from django.contrib import admin

from .models import Summary, Keyword
from transcriptions.models import Transcription


@admin.register(Summary)
class SummaryAdmin(admin.ModelAdmin):
	list_display = ['transcription__media__title', 'owner', 'runtime', 'status', 'created_at']
	list_filter = ['status', 'owner']
	readonly_fields = ['id', 'transcription', 'owner', 'status', 'created_at', 'updated_at', 'runtime', 'last_error']
	class Meta:
		model = Summary


@admin.register(Keyword)
class KeywordAdmin(admin.ModelAdmin):
	list_display = ['summary__transcription__media__title', 'keyword', 'created_at']
	list_filter = ['summary__status', 'summary__owner']
	readonly_fields = ['id', 'keyword', 'created_at', 'updated_at']
