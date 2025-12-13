from django import forms

from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from files.models import Media
from languages.models import Language
from translations.models import Translation, Segment


class TranslateSelectForm(forms.Form):
	model = Translation
	language = forms.ModelChoiceField(
		queryset=Language.objects.filter(enabled=True).order_by("language_name"),
		required=True,
		label="Target language",
	)
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = "post"
		self.helper.add_input(Submit("submit", "Start Translation"))


class TranslationForm(forms.ModelForm):
	class Meta:
		model = Translation
		fields = ['srt_text']
		labels = {
			'srt_text': 'Translated Captions Text',
		}

class SegmentForm(forms.ModelForm):
	class Meta:
		model = Segment
		fields = ['idx', 'start', 'end', 'text']
		labels = {
			'idx': 'Index',
			'start': 'Start Time',
			'end': 'End Time',
			'text': 'Text',
		}
