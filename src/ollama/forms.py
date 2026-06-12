from django import forms

from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from .models import Summary
from languages.models import Language


class OllamaSummarySelectLanguageForm(forms.ModelForm):
	"""
	Form for selecting the language to summarize the transcription.
	Default language is English.
	POST /summary/create/
	"""
	class Meta:
		model = Summary
		fields = ['language']
		widgets = {
			'language': forms.Select(attrs={'class': 'form-select'}),
		}
		labels = {
			'language': 'Language',
		}
		help_texts = {
			'language': 'Select the language to summarize the transcription in.',
		}
		error_messages = {
			'language': {
				'required': 'Please select a language to summarize the transcription in.',
			}
		}
	def __init__(self, *args, **kwargs):
		kwargs.pop('owner', None)
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = "post"
		self.helper.add_input(Submit("submit", "Start Summary"))
		self.fields['language'].queryset = Language.objects.filter(enabled=True).order_by('language_name')
		self.fields['language'].widget.attrs.update({'class': 'form-select'})
		if not self.is_bound:
			english = Language.objects.filter(language_code='en', enabled=True).first()
			if english:
				self.initial['language'] = english.pk
