from django import forms

from languages.models import Language

from .models import (
	Dictionary,
	DictionaryUser,
	Conjunction,
	NoBreakAfter,
	Interjection,
	ProfanityPhrase,
)


class DictionaryForm(forms.ModelForm):
	class Meta:
		model = Dictionary
		fields = ['phrase', 'replacement', 'language']

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['language'].queryset = Language.objects.filter(enabled=True).order_by('language_name')


class DictionaryUserForm(forms.ModelForm):
	class Meta:
		model = DictionaryUser
		fields = ['phrase', 'replacement', 'language']

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['language'].queryset = Language.objects.filter(enabled=True).order_by('language_name')


class ConjunctionForm(forms.ModelForm):
	class Meta:
		model = Conjunction
		fields = ['item', 'language']

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['language'].queryset = Language.objects.filter(enabled=True).order_by('language_name')


class NoBreakAfterForm(forms.ModelForm):
	class Meta:
		model = NoBreakAfter
		fields = ['item', 'language']

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['language'].queryset = Language.objects.filter(enabled=True).order_by('language_name')


class InterjectionForm(forms.ModelForm):
	class Meta:
		model = Interjection
		fields = ['item', 'language']

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['language'].queryset = Language.objects.filter(enabled=True).order_by('language_name')


class ProfanityPhraseForm(forms.ModelForm):
	class Meta:
		model = ProfanityPhrase
		fields = ['phrase', 'language']

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['language'].queryset = Language.objects.filter(enabled=True).order_by('language_name')

