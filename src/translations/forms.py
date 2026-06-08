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


class TranslationTextForm(forms.Form):
	text = forms.CharField(label="Text", widget=forms.Textarea)
	original_language = forms.ModelChoiceField(
		queryset=Language.objects.filter(enabled=True, foreign_to_en=True),
		required=True,
		label="Original Language",
	)
	target_language = forms.ModelChoiceField(
		queryset=Language.objects.filter(enabled=True, en_to_foreign=True),
		required=True,
		label="Target Language",
	)
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = "post"
		self.helper.add_input(Submit("submit", "Translate"))
		self.fields['original_language'].initial = Language.objects.get(language_code="en")
		self.fields['target_language'].initial = Language.objects.get(language_code="fr")
		self.fields['original_language'].widget.attrs.update({'class': 'form-select', 'id': 'id_original_language'})
		self.fields['target_language'].widget.attrs.update({'class': 'form-select', 'id': 'id_target_language'})
		self.fields['text'].initial = "Hello, how are you?"
		self.fields['text'].widget.attrs.update({
			'class': 'form-control translation-textarea',
			'id': 'source-text',
			'rows': 12,
			'maxlength': 10000,
			'placeholder': 'Enter the text you want to translate.',
		})