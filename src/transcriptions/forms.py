from django import forms
from .models import Transcription, TranscriptionSegment


class TranscriptionForm(forms.ModelForm):
	class Meta:
		model = Transcription
		fields = ['srt_text']
		labels = {
			'srt_text': 'Captions Text',
		}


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
