import logging

from django.conf import settings

from dictionaries.models import Dictionary, DictionaryUser
from dictionaries.models import NoBreakAfter, Interjection, Conjunction
from dictionaries.utils import apply_dictionary_to_words

logger = logging.getLogger('transcriptions')


# Functions for SRT data

def format_ts(t):
	"""
	# SRT time format as H:M:S,mmm (hours:minutes:seconds,milliseconds)
	# Leading zeros preserved.
	"""
	h = int(t // 3600)
	m = int((t % 3600) // 60)
	s = int(t % 60)
	ms = int((t - int(t)) * 1000)
	return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def escape_vtt_text(text):
	"""Escape characters that are special in WebVTT cue text."""
	return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def compute_confidence(seg):
	score = 1.0
	if seg.avg_logprob is not None:
		score *= min(1.0, max(0.0, (seg.avg_logprob + 1.0)))
	if seg.no_speech_prob is not None:
		score *= (1.0 - seg.no_speech_prob)
	if seg.compression_ratio is not None:
		if seg.compression_ratio > 2.4:
			score *= 0.5
	return round(score, 3)


def join_words_for_srt(words):
	"""
	Join word tokens for one SRT line. 
	Collapse space around hyphen so hyphenated words stay together.
	(e.g. 'world -renowned' -> 'world-renowned').
	This is needed when using batched inference pipeline.
	"""
	text = " ".join(w.word.strip() for w in words)
	replacements = (
		(" - ", "-"),
		(" -", "-"),
		(" ,", ","),
		(" .", "."),
		(" !", "!"),
		(" ?", "?"),
		(" :", ":"),
		(" ;", ";"),
		(" %", "%"),
	)
	for old, new in replacements:
		text = text.replace(old, new)
	return text


def words_list_for_segment(segment_words):
	"""
	Create list of word records.
	Each record contains index (1-based), start, end, text (for subtitle segment).
	"""
	word_list = []
	for i, w in enumerate(segment_words, start=1):
		text = w.get("word", w.get("text", ""))
		if isinstance(text, str):
			text = text.strip()
		word_list.append({
			"idx": i,
			"start": w["start"],
			"end": w["end"],
			"text": text,
		})
	return word_list


### Constraints for subtitle segment rules

def check_hard_constraints(text, duration, max_chars, max_duration):
	""" Check hard constraints for a subtitle length and duration. """
	if (len(text) >= max_chars) or (duration >= max_duration):
		# Constraint met because outside the hard limits, therefore subtitle is flagged for segmentation
		return True
	return False


def check_soft_constraints(text, language):
	""" Check soft constraints for subtitle text. """
	
	# Don't break the segment after these words. Ex. "Dr.", "Mr."
	text = check_no_break_after(text, language)
	
	# Don't break the segment after conjunction words. Ex. "and", "or", "but", "yet", "so"
	text = check_conjunction(text, language)
	
	# Remove filler words from segment text. Ex. "um", "umm", "uh", "ah", "ohh"
	text = check_filler_words(text, language)
	
	return text


def check_no_break_after(text, language):
	""" Check subtitle text for no break after words. """
	try:
		nba_words = NoBreakAfter.objects.filter(language=language).values_list('item', flat=True)
	except NoBreakAfter.DoesNotExist:
		logger.error(f"Error getting no break after words from database NoBreakAfter model: e: {language}")
		return False
	# check segment text for no break after words. If found, return True.
	for word in nba_words:
		if word in text:
			return True
	return False


def no_break_after_check(segments_text, language):
	"""
	Replace ". " with ".\r\n" to put each sentence on its own line, except
	where the period belongs to a NoBreakAfter item (e.g. "Mr.", "e.g.").
	Mask each "{item} " with a sentinel containing no ". ", run the global
	replace, then restore. Longest items first so overlapping tokens
	(e.g. "e.g." vs "g.") mask correctly.
	"""
	no_break_after_list = list(NoBreakAfter.objects.filter(language=language).values_list('item', flat=True))
	if no_break_after_list:
		placeholders = {}
		for i, item in enumerate(sorted(no_break_after_list, key=len, reverse=True)):
			placeholder = f"\x00NOBRK{i}\x00"
			placeholders[placeholder] = item
			segments_text = segments_text.replace(f"{item} ", f"{placeholder} ")

		segments_text = segments_text.replace(". ", ".\r\n")
		for placeholder, item in placeholders.items():
			segments_text = segments_text.replace(placeholder, item)
		return segments_text
	else:
		return segments_text.replace(". ", ".\r\n")


def check_conjunction(text, language):
	""" 
	Check subtitle text for conjunction words. 
	Conjunction words are used to help define split points.
	"""
	try:
		conjunction_words = Conjunction.objects.filter(language=language).values_list('item', flat=True)
	except Exception as e:
		logger.error(f"Error getting conjunction words from database Conjunction model: {e}")
		return False
	# check segment text for conjunction words. If found, return True.
	for word in conjunction_words:
		if word in text:
			return True
	return False


def check_filler_words(text, language):
	""" Check subtitle text for filler words to be removed. """
	try:
		filler_words = Interjection.objects.filter(language=language).values_list('item', flat=True)
	except Exception as e:
		logger.error(f"Error getting filler words from database Interjection model: {e}")
		return False
	# remove filler words from text
	for word in filler_words:
		text = text.replace(word, "")
	return text


def check_cps(text, duration):
	""" 
	Check subtitle text Character Per Second (CPS) limit. 
	If the CPS is greater than the limit, cut the segment.
	If the CPS is above the ideal low, cut the segment.
	"""
	# CPS_IDEAL_HIGH = 17
	CPS_IDEAL_LOW = 12
	CPS_LIMIT = 20

	cps = len(text / duration)
	if cps > CPS_LIMIT:
		# split text into two lines
		# divide timing
		# mid = (start + end) / 2
		return True
	if cps >= CPS_IDEAL_LOW:
		return True
	return False


def apply_dictionary_replacements(words, language, user_id):
	""" Apply dictionary replacements to words list. """
	# Load the system and user dictionaries
	system_dictionary = []
	user_dictionary = []
	try:
		system_dictionary = list(Dictionary.objects.filter(language=language).values_list('phrase', 'replacement'))
	except Exception as e:
		error_msg = f"Error getting system dictionary from database: language={language.language_code}, user={user_id}, error={e}"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e
	if system_dictionary:
		words = apply_dictionary_to_words(words, system_dictionary)
		logger.debug(f"Applied system dictionary replacements: language={language.language_code}, user={user_id}")
		
	try:
		user_dictionary = list(DictionaryUser.objects.filter(owner=user_id, language=language).values_list('phrase', 'replacement'))
	except Exception as e:
		error_msg = f"Error getting user dictionary from database: language={language.language_code}, user={user_id}, error={e}"
		logger.error(error_msg)
		raise RuntimeError(error_msg) from e
	if user_dictionary:
		words = apply_dictionary_to_words(words, user_dictionary)
		logger.debug(f"Applied user dictionary replacements: language={language.language_code}, user={user_id}")

	return words


### -------------------------------------------------------------
### Subtitle Segmentation Rules
### -------------------------------------------------------------

def subtitle_segmentation_rules(words, max_chars, max_duration, min_duration, language, user_id):
	"""
	Subtitle Segmentation Rules:
	Processes aligned words into SRT-compatible subtitle segments.
	Returns a list of segment dictionaries: {index, start, end, text, words[{index, start, end, text}]}.
	"""
	segments = []
	current = []
	start_time = None

	words = apply_dictionary_replacements(words, language, user_id)

	# Compile subtitle text data
	for w in words:
		if "start" not in w or "end" not in w:
			logger.warning(f"Word is missing start or end timestamp: word={w}, language={language.language_code}, user={user_id}")
			continue

		if start_time is None:
			start_time = w["start"]

		current.append(w)
		text = " ".join([x["word"] for x in current])

		duration = w["end"] - start_time

		### handle hard and soft constraints
		## Hard-
		# min/max duration
		# max subtitle length
		# min subtitle duration
		## Soft-
		# check for no break afters, conjunctions, interjections

		#if (len(text) >= max_chars) or (duration >= max_duration):
		if check_hard_constraints(text, duration, max_chars, max_duration):
			segments.append({
				"start": start_time,
				"end": w["end"],
				"text": text,
				"words": words_list_for_segment(current),
			})
			# Reset current and start time for a new segment
			current = []
			start_time = None

	if current:
		joined = " ".join([x["word"] for x in current])
		segments.append({
			"start": current[0]["start"],
			"end": current[-1]["end"],
			"text": joined,
			"words": words_list_for_segment(current),
		})

	return segments
