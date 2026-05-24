from django import forms

from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from languages.models import Language
from .models import Translation, TranslationSegment


class TranslationSelectForm(forms.Form):
	model = Translation
	language = forms.ModelChoiceField(
		queryset=Language.objects.filter(enabled=True, en_to_foreign=True).exclude(language_code="en").order_by("language_name"),
		required=True,
		label="Target Language",
	)
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = "post"
		self.helper.add_input(Submit("submit", "Start Translation"))


class TranslationForm(forms.ModelForm):
	class Meta:
		model = Translation
		fields = ['status']
		labels = {
			'status': 'Translated Captions Text',
		}


class SegmentForm(forms.ModelForm):
	class Meta:
		model = TranslationSegment
		fields = ['idx', 'start', 'end', 'text']
		labels = {
			'idx': 'Index',
			'start': 'Start Time',
			'end': 'End Time',
			'text': 'Text',
		}
