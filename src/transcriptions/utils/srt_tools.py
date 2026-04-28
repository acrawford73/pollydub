from django.conf import settings

import logging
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
	List of word records, each with index (1-based), start, end, text (for subtitle segment payloads).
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


def subtitle_segmentation_rules(words, max_chars, max_duration):
	"""
	Subtitle Segmentation Rules:
	Process words into SRT-compatible segments.
	A segment is split into multiple segments if it exceeds the max characters or duration.
	Each returned dict includes ``words``: a list of ``{index, start, end, text}``
	(index is 1-based; start/end in seconds; text from the token).
	"""
	segments = []
	current = []
	start_time = None
	min_duration = 1.0

	for w in words:
		if "start" not in w or "end" not in w:
			logger.warning(f"Word missing start or end timestamp: {w}")
			continue

		if start_time is None:
			start_time = w["start"]

		current.append(w)
		text = " ".join([x["word"] for x in current])

		duration = w["end"] - start_time

		# handle hard and soft constraints

		if (len(text) >= max_chars) or (duration >= max_duration):
			segments.append({
				"start": start_time,
				"end": w["end"],
				"text": text,
				"words": words_list_for_segment(current),
			})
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
