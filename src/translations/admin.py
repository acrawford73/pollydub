from django.contrib import admin
from .models import Translation, TranslationMap, TranslationEngine
from .models import WhisperModel, ArgosModel


@admin.register(Translation)
class TranslationAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'status', 'media__original_language', 'target_language', 'owner__email', 'created_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'target_language']
	readonly_fields = ['id', 'owner', 'media', 'target_language', 'started_at', 'finished_at', 
		'created_at', 'updated_at', 'runtime', 'last_error']
	class Meta:
		model = Translation


@admin.register(TranslationMap)
class TranslationMapAdmin(admin.ModelAdmin):
	list_display = ['language_from', 'language_to', 'translation_model', 'engine']
	list_filter = ['translation_model', 'language_from', 'language_to']
	readonly_fields = ['id']
	class Meta:
		model = TranslationMap


@admin.register(TranslationEngine)
class TranslationEngineAdmin(admin.ModelAdmin):
	list_display = ['engine_name', 'description', 'enabled']
	list_filter = ['enabled']
	readonly_fields = ['id']
	class Meta:
		model = TranslationEngine


@admin.register(WhisperModel)
class WhisperModelAdmin(admin.ModelAdmin):
	list_display = ['model_size', 'model_size_offline', 'device', 'compute_type']
	list_filter = ['device', 'compute_type']
	readonly_fields = ['id']
	class Meta:
		model = WhisperModel


@admin.register(ArgosModel)
class ArgosModelAdmin(admin.ModelAdmin):
	list_display = ['language_name', 'language_code_from', 'language_code_to', 'model_name']
	readonly_fields = ['id']
	class Meta:
		model = ArgosModel
