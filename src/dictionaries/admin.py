from django.contrib import admin

from .models import Dictionary, DictionaryUser
from .models import NoBreakAfter, Interjection, Conjunction
from .models import ProfanityPhrase, ProfanityFilter
from .models import NameCase, Abbreviation


@admin.register(Dictionary)
class DictionaryAdmin(admin.ModelAdmin):
	list_display = ['phrase', 'replacement', 'language']
	search_fields = ['phrase', 'replacement']
	list_filter = ['language']
	readonly_fields = ['id']
	class Meta:
		model = Dictionary


@admin.register(DictionaryUser)
class DictionaryUserAdmin(admin.ModelAdmin):
	list_display = ['phrase', 'replacement', 'language']
	search_fields = ['phrase', 'replacement']
	list_filter = ['language', 'owner__email']
	readonly_fields = ['id']
	class Meta:
		model = DictionaryUser


@admin.register(NoBreakAfter)
class NoBreakAfterAdmin(admin.ModelAdmin):
	list_display = ['item', 'language']
	search_fields = ['item']
	list_filter = ['language']
	readonly_fields = ['id']
	class Meta:
		model = NoBreakAfter


@admin.register(Interjection)
class InterjectionAdmin(admin.ModelAdmin):
	list_display = ['item', 'language']
	search_fields = ['item']
	list_filter = ['language']
	readonly_fields = ['id']
	class Meta:
		model = Interjection


@admin.register(Conjunction)
class ConjunctionAdmin(admin.ModelAdmin):
	list_display = ['item', 'language']
	search_fields = ['item']
	list_filter = ['language']
	readonly_fields = ['id']
	class Meta:
		model = Conjunction


@admin.register(ProfanityPhrase)
class ProfanityPhraseAdmin(admin.ModelAdmin):
	list_display = ['phrase', 'language']
	search_fields = ['phrase']
	list_filter = ['language']
	readonly_fields = ['id']
	class Meta:
		model = ProfanityPhrase


@admin.register(ProfanityFilter)
class ProfanityFilterAdmin(admin.ModelAdmin):
	list_display = ['filter_type', 'description']
	search_fields = ['filter_type']
	list_filter = ['filter_type']
	readonly_fields = ['id']
	class Meta:
		model = ProfanityFilter


@admin.register(NameCase)
class NameCaseAdmin(admin.ModelAdmin):
	list_display = ['name', 'language']
	search_fields = ['name']
	list_filter = ['language']
	readonly_fields = ['id']
	class Meta:
		model = NameCase


@admin.register(Abbreviation)
class AbbreviationAdmin(admin.ModelAdmin):
	list_display = ['name', 'language']
	search_fields = ['name']
	list_filter = ['language']
	readonly_fields = ['id']
	class Meta:
		model = Abbreviation