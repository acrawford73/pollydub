import re
import logging

from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist

from .models import ProfanityFilter, ProfanityPhrase

logger = logging.getLogger('dictionaries')

User = get_user_model()


def get_default_profanity_filter():
	return ProfanityFilter.objects.filter(is_default=True).first()


def get_profanity_filter_for_user(user):
	if user is None:
		return get_default_profanity_filter()
	if not isinstance(user, User):
		try:
			user = User.objects.select_related('profile__profanity_filter').get(pk=user)
		except User.DoesNotExist:
			return get_default_profanity_filter()
	try:
		profile = user.profile
	except ObjectDoesNotExist:
		return get_default_profanity_filter()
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


def apply_profanity_filter_to_text(text, language, user):
	profanity_filter = get_profanity_filter_for_user(user)
	
	if profanity_filter is None:
		logger.warning(f"Profanity filter preference not set: language={language}, user={user}")
		return text
	
	logger.debug(f"Applying profanity filtering to text: filter={profanity_filter.filter_type}, language={language}, user={user}")
	
	try:
		phrases = list(ProfanityPhrase.objects.filter(language=language).values_list('phrase', flat=True))
	except Exception as e:
		logger.warning(f"Missing profanity phrases for language={language}, user={user}, error='{e}'")
		return text
	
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
