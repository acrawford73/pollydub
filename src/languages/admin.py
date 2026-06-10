from django.contrib import admin
from .models import Language, Font, FontStyle, LanguageFontUser


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
	list_display = ['language_name', 'language_name_native', 'language_code', 'font', 
		'transcribe', 'foreign_to_en', 'en_to_foreign', 'dub', 'rtl', 'enabled']
	search_fields = ['language_name', 'notes']
	list_filter = ['enabled', 'transcribe', 'en_to_foreign', 'foreign_to_en', 'foreign_to_foreign', 'dub', 'rtl']
	class Meta:
		model = Language


@admin.register(Font)
class FontAdmin(admin.ModelAdmin):
	list_display = ['font_name', 'font_style__style', 'enabled']
	search_fields = ['font_name']
	list_filter = ['font_style__style', 'enabled']
	class Meta:
		model = Font


@admin.register(FontStyle)
class FontStyleAdmin(admin.ModelAdmin):
	list_display = ['style']
	search_fields = ['style']
	class Meta:
		model = FontStyle


# @admin.register(FontMap)
# class FontMapAdmin(admin.ModelAdmin):
# 	list_display = ['font', 'style', 'enabled']
# 	# search_fields = ['style']
# 	list_filter = ['style', 'enabled']
# 	class Meta:
# 		model = FontMap


@admin.register(LanguageFontUser)
class LanguageFontUserAdmin(admin.ModelAdmin):
	""" Per-user caption font override for a language; falls back to Language.font when unset. """
	list_display = ['owner', 'language', 'font']
	search_fields = ['owner__email', 'language__language_name', 'font__font_name']
	list_filter = ['language', 'font']
	class Meta:
		model = LanguageFontUser

