
from django import forms

from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from languages.models import Language
from .models import Transcription, TranscriptionSegment


class TranscriptionSelectForm(forms.Form):
	model = Transcription
	language = forms.ModelChoiceField(
		queryset=Language.objects.filter(enabled=True).order_by("language_name"),
		required=True,
		label="Original language",
	)
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = "post"
		self.helper.add_input(Submit("submit", "Start Transcription"))


# class TranscriptionForm(forms.ModelForm):
# 	class Meta:
# 		model = Transcription
# 		fields = ['srt_text']
# 		labels = {
# 			'srt_text': 'Transcribed Captions Text',
# 		}


class SegmentForm(forms.ModelForm):
	class Meta:
		model = TranscriptionSegment
		fields = ['idx', 'start', 'end', 'text']
		labels = {
			'idx': 'Index',
			'start': 'Start Time',
			'end': 'End Time',
			'text': 'Text',
		}
