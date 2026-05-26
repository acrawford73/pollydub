from django.contrib import admin
from .models import Dub, Voice, DubType


@admin.register(Dub)
class DubAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'status', 'target_language', 'voice', 'created_at', 'finished_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'owner__email']
	readonly_fields = ['id', 'owner', 'media', 'dub_file', 'target_language', 'voice', 'metadata', 
	'checksum_sha256', 'started_at', 'finished_at', 'created_at', 'updated_at', 
		'runtime', 'last_error']
	class Meta:
		model = Dub


@admin.register(Voice)
class VoiceAdmin(admin.ModelAdmin):
	list_display = ['voice_name', 'voice_name_kokoro', 'language', 'gender', 'grade', 'default', 'enabled']
	search_fields = ['voice_name', 'voice_name_kokoro', 'style']
	list_filter = ['language', 'gender', 'default', 'enabled']
	class Meta:
		model = Voice


@admin.register(DubType)
class DubTypeAdmin(admin.ModelAdmin):
	list_display = ['type_name']
	search_fields = ['type_name']
	list_filter = ['type_name']
	class Meta:
		model = DubType
