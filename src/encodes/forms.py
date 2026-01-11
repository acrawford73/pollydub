from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit
from files.models import Media
from languages.models import Language


class EncodeSelectTranscriptionForm(forms.Form):
	""" Form for selecting which captions to burn into the video. """
	language = forms.ModelChoiceField(
		queryset=Language.objects.filter(enabled=True).order_by('language_name'),
		required=True,
		label='Transcribed captions to burn-in',
	)
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Queue Encode'))


class EncodeSelectTranslationForm(forms.Form):
	""" Form for selecting which captions to burn into the video. """
	language = forms.ModelChoiceField(
		queryset=Language.objects.filter(enabled=True).order_by('language_name'),
		required=True,
		label='Translated captions to burn-in',
	)
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Queue encode'))
