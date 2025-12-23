from django.contrib import admin
from .models import Translation, TranslationSegment, TranslationMap
from .models import WhisperModel, ArgosModel, MarianModel


@admin.register(Translation)
class TranslationAdmin(admin.ModelAdmin):
	list_display = ['id', 'media__title', 'owner__email', 'target_language', 'created_at', 'status']
	list_filter = ['status', 'target_language']
	readonly_fields = ['id', 'media', 'target_language', 'started_at', 'finished_at', 
		'created_at', 'updated_at', 'runtime', 'status', 'last_error']
	class Meta:
		model = Translation


@admin.register(WhisperModel)
class WhisperModelAdmin(admin.ModelAdmin):
	list_display = ['model_size', 'model_size_offline', 'device', 'compute_type', 'enabled']
	list_filter = ['enabled', 'device', 'compute_type']
	class Meta:
		model = WhisperModel


@admin.register(TranslationMap)
class TranslationMapAdmin(admin.ModelAdmin):
	list_display = ['translation_name', 'language_from', 'language_to', 'translation_model', 'enabled']
	list_filter = ['enabled', 'translation_model']
	class Meta:
		model = TranslationMap


@admin.register(ArgosModel)
class ArgosModelAdmin(admin.ModelAdmin):
	list_display = ['language_name', 'language_code_from', 'language_code_to', 'model_name', 'enabled']
	list_filter = ['enabled']
	class Meta:
		model = ArgosModel


@admin.register(MarianModel)
class MarianModelAdmin(admin.ModelAdmin):
	list_display = ['language_name', 'model_name', 'enabled']
	list_filter = ['enabled']
	class Meta:
		model = MarianModel


@admin.register(TranslationSegment)
class TranslationSegmentAdmin(admin.ModelAdmin):
	list_display = ['id', 'translation__media__title', 'translation__owner__email']
	list_filter = ['translation__status', 'translation__target_language']
	readonly_fields = ['id', 'translation', 'idx', 'start', 'end', 'text']
	class Meta:
		model = TranslationSegment
