from django.contrib import admin
from .models import Language, Font, FontStyle, FontMap, Voice


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
	list_display = ['language_name', 'language_code', 'font', 'original_supported', 'enabled']
	search_fields = ['language_name']
	list_filter = ['enabled']
	class Meta:
		model = Language


@admin.register(Font)
class FontAdmin(admin.ModelAdmin):
	list_display = ['font_name', 'style', 'enabled']
	search_fields = ['font_name']
	list_filter = ['enabled']
	class Meta:
		model = Font


@admin.register(FontStyle)
class FontStyleAdmin(admin.ModelAdmin):
	list_display = ['style']
	search_fields = ['style']
	class Meta:
		model = FontStyle


@admin.register(FontMap)
class FontMapAdmin(admin.ModelAdmin):
	list_display = ['font__font_name', 'style__style', 'enabled']
	# search_fields = ['style']
	list_filter = ['style', 'enabled']
	class Meta:
		model = FontMap


@admin.register(Voice)
class VoiceAdmin(admin.ModelAdmin):
	list_display = ['voice_name', 'enabled']
	search_fields = ['voice_name']
	list_filter = ['enabled']
	class Meta:
		model = Voice
