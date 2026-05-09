from django.contrib import admin
from .models import Dub, Voice


@admin.register(Dub)
class DubAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'status', 'owner__email', 'created_at', 'finished_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'owner__email']
	readonly_fields = ['id', 'owner', 'media', 'dub_file', 'target_language', 'media_type', 
		'metadata', 'checksum_sha256', 'started_at', 'finished_at', 'created_at', 'updated_at', 
		'runtime', 'status', 'last_error']
	class Meta:
		model = Dub


@admin.register(Voice)
class VoiceAdmin(admin.ModelAdmin):
	list_display = ['voice_name', 'voice_name_kokoro', 'language', 'grade', 'enabled']
	search_fields = ['voice_name']
	list_filter = ['language', 'enabled']
	class Meta:
		model = Voice
