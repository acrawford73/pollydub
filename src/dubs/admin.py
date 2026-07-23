from django.contrib import admin
from .models import Dub, Voice, DubType, DubEngine, DubMap


@admin.register(Dub)
class DubAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'status', 'target_language', 'voice', 'owner__email', 'created_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status']
	readonly_fields = ['id', 'owner', 'media', 'dub_file', 'dub_file_preview', 'target_language', 'voice', 
	'started_at', 'finished_at', 'created_at', 'updated_at', 
		'runtime', 'last_error']
	class Meta:
		model = Dub


@admin.register(Voice)
class VoiceAdmin(admin.ModelAdmin):
	list_display = ['voice_name', 'voice_name_kokoro', 'language', 'gender', 'grade', 'default', 'enabled']
	search_fields = ['voice_name', 'voice_name_kokoro', 'style']
	list_filter = ['language', 'gender', 'default', 'enabled']
	readonly_fields = ['id']
	class Meta:
		model = Voice


@admin.register(DubType)
class DubTypeAdmin(admin.ModelAdmin):
	list_display = ['name', 'description']
	search_fields = ['name']
	list_filter = ['name']
	readonly_fields = ['id']
	class Meta:
		model = DubType


@admin.register(DubEngine)
class DubEngineAdmin(admin.ModelAdmin):
	list_display = ['name', 'description', 'enabled']
	search_fields = ['name']
	list_filter = ['enabled']
	readonly_fields = ['id']
	class Meta:
		model = DubEngine


@admin.register(DubMap)
class DubMapAdmin(admin.ModelAdmin):
	list_display = ['language', 'engine', 'model', 'voice', 'enabled']
	search_fields = ['language', 'engine', 'model', 'voice']
	list_filter = ['language', 'enabled', 'support_ssml', 'support_cloning', 'gpu_required']
	readonly_fields = ['id']
	class Meta:
		model = DubMap
