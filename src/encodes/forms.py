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
	The original_language of the transcription is used.
	Query the Media's Transcription for the original_language.
	"""
	model = Media	
	language = forms.ModelChoiceField(
		queryset=Media.objects.get(id=media.id).select_related('original_language'),
		required=True,
		label='Transcription Encode',
	)
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Create Video'))


class EncodeSelectTranslationForm(forms.Form):
	"""
	Form for selecting a single language.
	Grab the languages that were translated for the media.
	Display a checklist of translated languages to select.
	"""
	language = forms.ModelChoiceField(
		queryset=Language.objects.filter(enabled=True).order_by('language_name'),
		required=True,
		label='Translation Encode',
	)
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Create Video'))


# class EncodeSelectTranslationMultiSubForm(forms.Form):
# 	""" 
# 	Form for selecting specific languages for multiple SoftSub subtitles (MultiSubs).
# 	Uses a checkbox list of languages.
# 	If English is selected, the subtitles will have to come from the transcription.
# 	The list of selectable languages must come from the media's translations' target languages. English is included.
# 	"""
# 	languages = forms.InlineCheckboxes()
# 	def __init__(self, media: Media, *args, **kwargs):
# 		super().__init__(*args, **kwargs)
# 		self.helper = FormHelper()
# 		self.helper.form_method = 'post'
# 		self.helper.add_input(Submit('submit', 'Create Video'))

# 		# add english at the top first, then the rest of the available translated languages
# 		languages = [Language.objects.get(language_code='en')] + list(Language.objects.filter(id__in=media.translations.filter(status=Translation.Status.COMPLETE).values_list('target_language', flat=True)).order_by('language_name'))
# 		self.fields['languages'] = forms.InlineCheckboxes(
# 			queryset=languages,
# 			required=True,
# 			label='Languages for MultiSubs',
# 		)
