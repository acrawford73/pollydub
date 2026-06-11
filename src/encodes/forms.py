from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription
from translations.models import Translation


class EncodeSelectTranscriptionForm(forms.Form):
	"""
	Form for encoding a transcription to video.
	Uses the media's original_language (same as the transcription language).
	"""
	language = forms.ModelChoiceField(
		queryset=Language.objects.none(),
		required=True,
		label='Transcription Encode',
	)

	def __init__(self, *args, media=None, **kwargs):
		super().__init__(*args, **kwargs)
		if media is not None and media.original_language_id:
			lang = media.original_language
			self.fields['language'].queryset = Language.objects.filter(
				pk=lang.pk,
				enabled=True,
			)
			self.fields['language'].initial = lang
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Create Video'))


class EncodeSelectTranslationForm(forms.Form):
	"""
	Form for selecting target language(s) to encode from completed translations.
	Rendered as checkboxes in the Encodes tab. 
	HardSub and SoftSub accept one language.
	MultiSub requires two or more languages.
	"""
	language = forms.ModelMultipleChoiceField(
		queryset=Language.objects.none(),
		required=True,
		label='Translation languages',
		widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
		error_messages={'required': 'Please choose one language for a HardSub or SoftSub.'},
	)

	def __init__(self, *args, media=None, **kwargs):
		super().__init__(*args, **kwargs)
		if media is not None:
			language_ids = {
				translation.target_language_id
				for translation in media.translations.all()
				if translation.status == Translation.Status.COMPLETE
			}
			self.fields['language'].queryset = Language.objects.filter(
				id__in=language_ids,
			).order_by('language_name')
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Create Video'))

	@property
	def has_language_choices(self):
		return self.fields['language'].queryset.exists()


class EncodeSelectTranslationDubForm(forms.Form):
	"""
	Form for selecting target language(s) to encode from completed translations with a dubbed audio.
	Rendered as checkboxes in the Encodes tab. 
	HardSub and SoftSub accept one language.
	MultiSub requires two or more languages.
	"""
	language = forms.ModelMultipleChoiceField(
		queryset=Language.objects.none(),
		required=True,
		label='Translation languages',
		widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
		error_messages={'required': 'Please choose one language for a HardSub or SoftSub.'},
	)

	def __init__(self, *args, media=None, dub=None, **kwargs):
		super().__init__(*args, **kwargs)
		if media is not None:
			language_ids = {
				translation.target_language_id
				for translation in media.translations.all()
				if translation.status == Translation.Status.COMPLETE
			}
			self.fields['language'].queryset = Language.objects.filter(id__in=language_ids).order_by('language_name')
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Create Video'))

	@property
	def has_language_choices(self):
		return self.fields['language'].queryset.exists()
