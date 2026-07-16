import re
import logging

from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist

from dictionaries.models import ProfanityFilter, ProfanityPhrase

logger = logging.getLogger('dictionaries')

User = get_user_model()


def get_profanity_filter_for_user(user_id):
	if user_id is None:
		return None
	if isinstance(user_id, User):
		user = user_id
	else:
		try:
			user = User.objects.select_related('profile', 'profile__profanity_filter').get(pk=user_id)
		except User.DoesNotExist:
			return None
	try:
		profile = user.profile
	except ObjectDoesNotExist:
		return None
	if profile.profanity_filter_id:
		return profile.profanity_filter
	return None


def redact_phrase(phrase, filter_type):
	if filter_type == 'F***':
		if len(phrase) <= 1:
			return '*' * len(phrase)
		return phrase[0] + '*' * (len(phrase) - 1)
	if filter_type == 'F**k':
		if len(phrase) <= 2:
			return '*' * len(phrase)
		return phrase[0] + '*' * (len(phrase) - 2) + phrase[-1]
	if filter_type == '****':
		return '*' * len(phrase)
	if filter_type == '[****]':
		return '[' + '*' * len(phrase) + ']'
	if filter_type == '[____]':
		return '[' + '_' * len(phrase) + ']'
	return '*' * len(phrase)


def split_token_edge_punctuation(token):
	"""Split a token into leading punctuation, core text, and trailing punctuation."""
	if not isinstance(token, str):
		token = str(token)
	token = token.strip()
	leading_match = re.match(r'^[\s.,!?;:\'\"()\[\]{}]+', token)
	leading = leading_match.group(0) if leading_match else ''
	remainder = token[len(leading):]
	trailing_match = re.search(r'[\s.,!?;:\'\"()\[\]{}]+$', remainder)
	trailing = trailing_match.group(0) if trailing_match else ''
	core = remainder[:-len(trailing)] if trailing else remainder
	return leading, core, trailing


def normalize_token_for_match(token):
	"""Strip whitespace and edge punctuation for exact-case dictionary matching."""
	_, core, _ = split_token_edge_punctuation(token)
	return core


def replacement_with_edge_punctuation(replacement, leading, trailing):
	"""Attach preserved edge punctuation to a dictionary replacement."""
	return f"{leading}{replacement}{trailing}"


def build_dictionary_maps(entries):
	"""Build single- and multi-token lookup maps from dictionary entries."""
	single_token_map = {}
	multi_token_map = {}
	max_phrase_len = 1

	# Longest phrases first so multi-token entries win over shorter overlaps.
	sorted_entries = sorted(
		entries,
		key=lambda item: (-len(item[0].split()), -len(item[0]), item[0]),
	)

	for phrase, replacement in sorted_entries:
		if not phrase or phrase == replacement:
			continue
		tokens = phrase.split()
		if len(tokens) == 1:
			key = normalize_token_for_match(tokens[0])
			if key:
				single_token_map[key] = replacement
		else:
			key = tuple(normalize_token_for_match(token) for token in tokens)
			if all(key):
				multi_token_map[key] = replacement
				max_phrase_len = max(max_phrase_len, len(key))

	return single_token_map, multi_token_map, max_phrase_len


def apply_dictionary_to_words(words, entries):
	"""Apply dictionary phrase replacements to aligned word records in one pass."""
	if not entries or not words:
		return list(words) if words else []

	single_token_map, multi_token_map, max_phrase_len = build_dictionary_maps(entries)
	if not single_token_map and not multi_token_map:
		return list(words)

	result = []
	words_list = list(words)
	i = 0

	while i < len(words_list):
		word_record = words_list[i]
		matched = False

		if max_phrase_len > 1 and multi_token_map:
			# Try longest candidate phrases first at this position.
			for size in range(min(max_phrase_len, len(words_list) - i), 1, -1):
				key_parts = []
				valid = True
				for offset in range(size):
					token = words_list[i + offset].get("word", words_list[i + offset].get("text", ""))
					normalized = normalize_token_for_match(token)
					if not normalized:
						valid = False
						break
					key_parts.append(normalized)
				if not valid:
					continue
				key = tuple(key_parts)
				if key not in multi_token_map:
					continue
				replacement = multi_token_map[key]
				first_token = words_list[i].get("word", words_list[i].get("text", ""))
				last_token = words_list[i + size - 1].get("word", words_list[i + size - 1].get("text", ""))
				first_leading, _, _ = split_token_edge_punctuation(first_token)
				_, _, last_trailing = split_token_edge_punctuation(last_token)
				replacement_text = replacement_with_edge_punctuation(replacement, first_leading, last_trailing)
				new_word = dict(words_list[i])
				new_word["word"] = replacement_text
				if "text" in new_word:
					new_word["text"] = replacement_text
				new_word["start"] = words_list[i]["start"]
				new_word["end"] = words_list[i + size - 1]["end"]
				result.append(new_word)
				i += size
				matched = True
				break

		if matched:
			continue

		token = word_record.get("word", word_record.get("text", ""))
		normalized = normalize_token_for_match(token)
		if normalized and normalized in single_token_map:
			replacement = single_token_map[normalized]
			leading, _, trailing = split_token_edge_punctuation(token)
			replacement_text = replacement_with_edge_punctuation(replacement, leading, trailing)
			new_word = dict(word_record)
			new_word["word"] = replacement_text
			if "text" in new_word:
				new_word["text"] = replacement_text
			result.append(new_word)
		else:
			result.append(word_record)
		i += 1

	return result


def apply_profanity_filter_to_text(text, language, user_id):
	""" Apply profanity filter to text. 
	Args:
		text: Text to filter
		language: Language instance or id for profanity phrase lookup
		user_id: User instance or id for profanity filter settings
	"""
	profanity_filter = get_profanity_filter_for_user(user_id)
	
	if profanity_filter is None:
		return text
	
	try:
		phrases = list(ProfanityPhrase.objects.filter(language=language).values_list('phrase', flat=True))
	except Exception as e:
		logger.warning(f"Missing profanity phrases for language={language.language_code}, user={user_id.id}, error='{e}'")
		return text
	
	logger.debug(f"Applying profanity filtering to text: format='{profanity_filter.filter_type}', language={language.language_code}, user={user_id.id}")

	# Longest phrases first so "word1 word2" is matched before "word1".
	phrases.sort(key=lambda phrase: (-len(phrase), phrase))
	filter_type = profanity_filter.filter_type
	for phrase in phrases:
		if not phrase:
			continue
		# Whole-word/phrase only; avoid redacting substrings (e.g. "ass" inside "class").
		pattern = re.compile(rf'\b{re.escape(phrase)}\b', re.IGNORECASE)
		text = pattern.sub(lambda match: redact_phrase(match.group(0), filter_type), text)
	return text
