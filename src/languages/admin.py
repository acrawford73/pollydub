from django.contrib import admin
from .models import Language, Font, Voice


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
	list_display = ['language_name', 'code_iso_639_1', 'enabled']
	search_fields = ['language_name']
	list_filter = ['enabled']
	class Meta:
		model = Language


@admin.register(Font)
class FontAdmin(admin.ModelAdmin):
	list_display = ['font_name', 'enabled']
	search_fields = ['font_name']
	class Meta:
		model = Font


@admin.register(Voice)
class VoiceAdmin(admin.ModelAdmin):
	list_display = ['voice_name', 'enabled']
	search_fields = ['voice_name']
	class Meta:
		model = Voice
