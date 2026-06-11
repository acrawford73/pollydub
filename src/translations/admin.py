from django.contrib import admin
from .models import Translation, TranslationMap
from .models import WhisperModel, ArgosModel


@admin.register(Translation)
class TranslationAdmin(admin.ModelAdmin):
	list_display = ['media__title', 'status', 'media__original_language', 'target_language', 'owner__email', 'created_at']
	search_fields = ['media__title', 'owner__email', 'last_error']
	list_filter = ['status', 'target_language']
	readonly_fields = ['id', 'owner', 'media', 'target_language', 'started_at', 'finished_at', 
		'created_at', 'updated_at', 'runtime', 'status', 'last_error']
	class Meta:
		model = Translation


@admin.register(TranslationMap)
class TranslationMapAdmin(admin.ModelAdmin):
	list_display = ['language_from', 'language_to', 'translation_model']
	list_filter = ['translation_model', 'language_from', 'language_to']
	class Meta:
		model = TranslationMap


@admin.register(WhisperModel)
class WhisperModelAdmin(admin.ModelAdmin):
	list_display = ['model_size', 'model_size_offline', 'device', 'compute_type']
	list_filter = ['device', 'compute_type']
	class Meta:
		model = WhisperModel


@admin.register(ArgosModel)
class ArgosModelAdmin(admin.ModelAdmin):
	list_display = ['language_name', 'language_code_from', 'language_code_to', 'model_name']
	class Meta:
		model = ArgosModel
