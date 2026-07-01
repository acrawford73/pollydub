from collections import defaultdict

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
		self._voice_by_pk = {}
		super().__init__(*args, **kwargs)
		if media is None:
			return

		translations = list(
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
		language_ids = [translation.target_language_id for translation in translations]
		voices_by_language = defaultdict(list)
		if language_ids:
			for voice in Voice.objects.filter(
				language_id__in=language_ids,
				enabled=True,
			).select_related('language').order_by('language__language_name', 'grade', 'voice_name'):
				voices_by_language[voice.language_id].append(voice)
				self._voice_by_pk[voice.pk] = voice

		for translation in translations:
			lang = translation.target_language
			voices = voices_by_language.get(lang.id, [])
			if not voices:
				continue

			lang_field_name = f'lang_{lang.id}'
			voice_field_name = f'voice_{lang.id}'
			default_voice = next((voice for voice in voices if voice.default), voices[0])

			self.fields[lang_field_name] = forms.BooleanField(
				required=False,
				label=str(lang),
				widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
			)
			self.fields[voice_field_name] = forms.ChoiceField(
				choices=[(voice.pk, str(voice)) for voice in voices],
				required=False,
				label='Voice',
				initial=default_voice.pk,
				widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
			)
			self._rows.append({
				'language': lang,
				'lang_field': self[lang_field_name],
				'voice_field': self[voice_field_name],
				'lang_field_name': lang_field_name,
				'voice_field_name': voice_field_name,
			})

		if len(self._rows) == 1:
			self.fields[self._rows[0]['lang_field_name']].initial = True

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
			lang_field_name = row['lang_field_name']
			voice_field_name = row['voice_field_name']

			if not cleaned_data.get(lang_field_name):
				continue

			voice_pk = cleaned_data.get(voice_field_name)
			voice = self._voice_by_pk.get(int(voice_pk)) if voice_pk else None
			if not voice:
				self.add_error(voice_field_name, 'Please select a voice for this language.')
				continue

			selections.append((lang, voice))

		if not selections and not self.errors:
			raise ValidationError('Please select at least one language to create a voiceover.')

		cleaned_data['selections'] = selections
		return cleaned_data
