from django import forms
from django.core.exceptions import ValidationError
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from dubs.models import Dub
from files.models import Media
from languages.models import Language
from transcriptions.models import Transcription
from translations.models import Translation


def dub_missing_message(language_names):
	if isinstance(language_names, str):
		names = language_names
	else:
		name_list = [getattr(lang, 'language_name', str(lang)) for lang in language_names]
		if len(name_list) == 1:
			names = name_list[0]
		elif len(name_list) == 2:
			names = f"{name_list[0]} and {name_list[1]}"
		else:
			names = ", ".join(name_list[:-1]) + f", and {name_list[-1]}"
	return (
		f"The dubbed audio for {names} doesn't exist yet. "
		f"Please create dubbed audio for {names}, then create the encode."
	)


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
			self.fields['language'].queryset = Language.objects.filter(pk=lang.pk, enabled=True)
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
		kwargs.setdefault('auto_id', 'encode_translation_%s')
		super().__init__(*args, **kwargs)
		if media is not None:
			language_ids = {
				translation.target_language_id
				for translation in media.translations.all()
				if translation.status == Translation.Status.COMPLETE
			}
			queryset = Language.objects.filter(id__in=language_ids).order_by('language_name')
			self.fields['language'].queryset = queryset
			if len(language_ids) == 1:
				language = queryset.first()
				if language:
					self.fields['language'].initial = [language.pk]
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Create Video'))

	@property
	def has_language_choices(self):
		return self.fields['language'].queryset.exists()

	@property
	def has_multiple_language_choices(self):
		return self.fields['language'].queryset.count() > 1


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
	dub_type = forms.ChoiceField(
		choices=Dub.DubType.choices,
		required=True,
		label='Dub type',
		initial=Dub.DubType.VOICEOVER,
		widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
	)

	def __init__(self, *args, media=None, **kwargs):
		kwargs.setdefault('auto_id', 'encode_dub_%s')
		super().__init__(*args, **kwargs)
		self._dubbed_language_ids = set()
		if media is not None:
			language_ids = {
				translation.target_language_id
				for translation in media.translations.all()
				if translation.status == Translation.Status.COMPLETE
			}
			queryset = Language.objects.filter(id__in=language_ids).order_by('language_name')
			self.fields['language'].queryset = queryset
			if len(language_ids) == 1:
				language = queryset.first()
				if language:
					self.fields['language'].initial = [language.pk]
			self._dubbed_language_ids = set(
				media.dubs.filter(status=Dub.Status.COMPLETE).values_list('target_language_id', flat=True)
			)
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Create Video'))

	@property
	def has_language_choices(self):
		return self.fields['language'].queryset.exists()

	@property
	def has_multiple_language_choices(self):
		return self.fields['language'].queryset.count() > 1

	@property
	def dubbed_language_ids(self):
		return sorted(self._dubbed_language_ids)

	def clean(self):
		cleaned_data = super().clean()
		languages = cleaned_data.get('language')
		if not languages:
			return cleaned_data
		missing = [lang for lang in languages if lang.id not in self._dubbed_language_ids]
		if missing:
			raise ValidationError(dub_missing_message(missing))
		return cleaned_data
