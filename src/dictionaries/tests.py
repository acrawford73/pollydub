from django.test import TestCase

from dictionaries.models import ProfanityFilter, ProfanityPhrase
from dictionaries.utils import apply_profanity_filter_to_text
from languages.models import Language


class ProfanityFilterWordBoundaryTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		cls.language = Language.objects.create(
			language_name='English',
			language_code='en-profanity-test',
		)
		cls.profanity_filter = ProfanityFilter.objects.create(
			filter_type='****',
			is_default=True,
		)

	def test_does_not_redact_substring_inside_longer_word(self):
		ProfanityPhrase.objects.create(phrase='ass', language=self.language)

		result = apply_profanity_filter_to_text('I went to class today', self.language, None)

		self.assertEqual(result, 'I went to class today')

	def test_redacts_standalone_word(self):
		ProfanityPhrase.objects.create(phrase='ass', language=self.language)

		result = apply_profanity_filter_to_text('What an ass!', self.language, None)

		self.assertEqual(result, 'What an ***!')

	def test_redacts_multi_word_phrase(self):
		ProfanityPhrase.objects.create(phrase='ass bandit', language=self.language)
		ProfanityPhrase.objects.create(phrase='ass', language=self.language)

		result = apply_profanity_filter_to_text('He is an ass bandit.', self.language, None)

		self.assertEqual(result, 'He is an **********.')
