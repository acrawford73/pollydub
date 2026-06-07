from django.test import SimpleTestCase

from dictionaries.utils import apply_dictionary_to_words, normalize_token_for_match


def word(token, start, end):
	return {"word": token, "start": start, "end": end}


class NormalizeTokenForMatchTests(SimpleTestCase):
	def test_strips_edge_punctuation_preserves_case(self):
		self.assertEqual(normalize_token_for_match("Starling,"), "Starling")
		self.assertEqual(normalize_token_for_match("  folks,  "), "folks")

	def test_preserves_exact_case(self):
		self.assertEqual(normalize_token_for_match("stupiders"), "stupiders")
		self.assertNotEqual(normalize_token_for_match("stupiders"), "Stupiders")


class ApplyDictionaryToWordsTests(SimpleTestCase):
	def test_single_token_exact_case_match(self):
		words = [word("Stupiders", 0.0, 0.5), word("stupiders", 0.6, 1.0)]
		entries = [("Stupiders", "Stew Peters")]

		result = apply_dictionary_to_words(words, entries)

		self.assertEqual(result[0]["word"], "Stew Peters")
		self.assertEqual(result[1]["word"], "stupiders")

	def test_multi_token_phrase_merges_timing(self):
		words = [word("law", 1.0, 1.2), word("fair", 1.2, 1.5)]
		entries = [("law fair", "lawfare")]

		result = apply_dictionary_to_words(words, entries)

		self.assertEqual(len(result), 1)
		self.assertEqual(result[0]["word"], "lawfare")
		self.assertEqual(result[0]["start"], 1.0)
		self.assertEqual(result[0]["end"], 1.5)

	def test_longer_phrase_matched_before_shorter(self):
		words = [
			word("La", 0.0, 0.2),
			word("Quinta", 0.2, 0.5),
			word("Colubno", 0.5, 0.9),
		]
		entries = [
			("La", "L"),
			("La Quinta", "La Q"),
			("La Quinta Colubno", "La Quinta Columna"),
		]

		result = apply_dictionary_to_words(words, entries)

		self.assertEqual(len(result), 1)
		self.assertEqual(result[0]["word"], "La Quinta Columna")
		self.assertEqual(result[0]["start"], 0.0)
		self.assertEqual(result[0]["end"], 0.9)

	def test_longer_phrase_wins_over_single_token_prefix(self):
		words = [word("argo", 0.0, 0.3), word("etia", 0.3, 0.6)]
		entries = [
			("argo", "Argo"),
			("argo etia", "Ars Goetia"),
		]

		result = apply_dictionary_to_words(words, entries)

		self.assertEqual(len(result), 1)
		self.assertEqual(result[0]["word"], "Ars Goetia")

	def test_punctuation_on_token_boundary(self):
		words = [word("Starling,", 2.0, 2.4)]
		entries = [("Starling", "Starlink")]

		result = apply_dictionary_to_words(words, entries)

		self.assertEqual(result[0]["word"], "Starlink,")

	def test_punctuation_preserved_on_multi_token_phrase(self):
		words = [word("law", 1.0, 1.2), word("fair,", 1.2, 1.5)]
		entries = [("law fair", "lawfare")]

		result = apply_dictionary_to_words(words, entries)

		self.assertEqual(result[0]["word"], "lawfare,")

	def test_user_pass_overrides_system(self):
		words = [word("Alpha", 0.0, 0.5)]
		system_entries = [("Alpha", "Beta")]
		user_entries = [("Beta", "Gamma")]

		after_system = apply_dictionary_to_words(words, system_entries)
		result = apply_dictionary_to_words(after_system, user_entries)

		self.assertEqual(result[0]["word"], "Gamma")

	def test_no_substring_replacement_inside_token(self):
		words = [word("crumble", 0.0, 0.5)]
		entries = [("rumble", "Rumble")]

		result = apply_dictionary_to_words(words, entries)

		self.assertEqual(result[0]["word"], "crumble")

	def test_empty_dictionary_is_no_op(self):
		words = [word("hello", 0.0, 0.5)]

		result = apply_dictionary_to_words(words, [])

		self.assertEqual(result, words)

	def test_skips_no_op_replacements(self):
		words = [word("same", 0.0, 0.5)]
		entries = [("same", "same"), ("other", "changed")]

		result = apply_dictionary_to_words(words, entries)

		self.assertEqual(result[0]["word"], "same")
