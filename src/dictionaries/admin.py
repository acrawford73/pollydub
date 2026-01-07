from django.contrib import admin

from .models import Dictionary, DictionaryUser


@admin.register(Dictionary)
class DictionaryAdmin(admin.ModelAdmin):
	list_display = ['phrase', 'replacement', 'language']
	search_fields = ['phrase', 'replacement']
	list_filter = ['language']
	class Meta:
		model = Dictionary


@admin.register(DictionaryUser)
class DictionaryUserAdmin(admin.ModelAdmin):
	list_display = ['phrase', 'replacement', 'language']
	search_fields = ['phrase', 'replacement']
	list_filter = ['language', 'owner__email']
	class Meta:
		model = DictionaryUser
