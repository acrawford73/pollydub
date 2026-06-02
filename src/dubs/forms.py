from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Exists, OuterRef

from files.models import Media
from translations.models import Translation, TranslationSegment

from .models import Dub, Voice


class DubSelectTranslationForm(forms.Form):
	"""
	Form for selecting one or more translation languages and a voice per language for dubbing.
	Fields are built dynamically from the media's complete translations.
	"""
	model = Dub

	def __init__(self, *args, media=None, **kwargs):
		self._rows = []
		super().__init__(*args, **kwargs)
		if media is None:
			return

		translations = (
			media.translations
			.filter(status=Translation.Status.COMPLETE)
			.filter(
				Exists(
					TranslationSegment.objects.filter(
						translation=OuterRef('pk'),
					).exclude(text='')
				)
			)
			.select_related('target_language')
			.order_by('target_language__language_name')
		)
		for translation in translations:
			lang = translation.target_language
			voices = Voice.objects.filter(language=lang, enabled=True)
			if not voices.exists():
				continue

			lang_field_name = f'lang_{lang.id}'
			voice_field_name = f'voice_{lang.id}'

			self.fields[lang_field_name] = forms.BooleanField(
				required=False,
				label=str(lang),
				widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
			)
			first_voice = voices.first()
			self.fields[voice_field_name] = forms.ModelChoiceField(
				queryset=voices,
				required=False,
				label='Voice',
				initial=first_voice,
				empty_label=None,
				widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
			)
			self._rows.append({
				'language': lang,
				'lang_field': self[lang_field_name],
				'voice_field': self[voice_field_name],
			})

	@property
	def translation_rows(self):
		return self._rows

	@property
	def has_rows(self):
		return bool(self._rows)

	def clean(self):
		cleaned_data = super().clean()
		selections = []

		for row in self._rows:
			lang = row['language']
			lang_field_name = f'lang_{lang.id}'
			voice_field_name = f'voice_{lang.id}'

			if not cleaned_data.get(lang_field_name):
				continue

			voice = cleaned_data.get(voice_field_name)
			if not voice:
				self.add_error(voice_field_name, 'Please select a voice for this language.')
				continue

			selections.append((lang, voice))

		if not selections and not self.errors:
			raise ValidationError('Please select at least one language to create a voiceover.')

		cleaned_data['selections'] = selections
		return cleaned_data
