from django.contrib import admin

from .models import Dictionary, DictionaryUser
from .models import Interjection, NoBreakAfter, Conjunction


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


@admin.register(Interjection)
class InterjectionAdmin(admin.ModelAdmin):
	list_display = ['item', 'language']
	search_fields = ['item']
	list_filter = ['language']
	class Meta:
		model = Interjection


@admin.register(NoBreakAfter)
class NoBreakAfterAdmin(admin.ModelAdmin):
	list_display = ['item', 'language']
	search_fields = ['item']
	list_filter = ['language']
	class Meta:
		model = NoBreakAfter


@admin.register(Conjunction)
class ConjunctionAdmin(admin.ModelAdmin):
	list_display = ['item', 'language']
	search_fields = ['item']
	list_filter = ['language']
	class Meta:
		model = Conjunction
