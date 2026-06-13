from django.contrib import admin

from .models import Summary, Keyword
from transcriptions.models import Transcription
from languages.models import Language


@admin.register(Summary)
class SummaryAdmin(admin.ModelAdmin):
	list_display = ['transcription__media__title', 'owner', 'runtime', 'status', 'created_at']
	list_filter = ['status', 'owner__email']
	readonly_fields = ['id', 'transcription', 'owner', 'language', 'status', 'started_at', 'finished_at', 'created_at', 'updated_at', 'runtime', 'last_error']
	class Meta:
		model = Summary


@admin.register(Keyword)
class KeywordAdmin(admin.ModelAdmin):
	list_display = ['summary__transcription__media__title', 'keyword']
	list_filter = ['summary__owner__email']
	readonly_fields = ['id', 'summary']
	exclude_fields = ['weight']
