from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase

from dictionaries.models import ProfanityFilter
from dictionaries.utils import apply_profanity_filter_to_text


class ProfanityFilterWordBoundaryTests(SimpleTestCase):
	def setUp(self):
		self.profanity_filter = ProfanityFilter(filter_type='****')
		self.mock_queryset = MagicMock()

	@patch('dictionaries.utils.ProfanityPhrase.objects.filter')
	@patch('dictionaries.utils.get_profanity_filter_for_user')
	def test_does_not_redact_substring_inside_longer_word(self, mock_get_filter, mock_phrase_filter):
		mock_get_filter.return_value = self.profanity_filter
		self.mock_queryset.values_list.return_value = ['ass']
		mock_phrase_filter.return_value = self.mock_queryset

		result = apply_profanity_filter_to_text('I went to class today', 1, None)

		self.assertEqual(result, 'I went to class today')

	@patch('dictionaries.utils.ProfanityPhrase.objects.filter')
	@patch('dictionaries.utils.get_profanity_filter_for_user')
	def test_redacts_standalone_word(self, mock_get_filter, mock_phrase_filter):
		mock_get_filter.return_value = self.profanity_filter
		self.mock_queryset.values_list.return_value = ['ass']
		mock_phrase_filter.return_value = self.mock_queryset

		result = apply_profanity_filter_to_text('What an ass!', 1, None)

		self.assertEqual(result, 'What an ****!')

	@patch('dictionaries.utils.ProfanityPhrase.objects.filter')
	@patch('dictionaries.utils.get_profanity_filter_for_user')
	def test_redacts_multi_word_phrase(self, mock_get_filter, mock_phrase_filter):
		mock_get_filter.return_value = self.profanity_filter
		self.mock_queryset.values_list.return_value = ['ass bandit', 'ass']
		mock_phrase_filter.return_value = self.mock_queryset

		result = apply_profanity_filter_to_text('He is an ass bandit.', 1, None)

		self.assertEqual(result, 'He is an **********.')
