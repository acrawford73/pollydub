import re
from translations.utils import whisper_local, argos_local


SENTENCE_END_RE = re.compile(r"[.!?]$")

# 1. Sentence grouping from segments
def group_segments_into_sentences(segments, pause_threshold=0.7, max_chars=500):
	"""
	segments: iterable of Segment objects ordered by idx
	returns: list of dicts with keys:
		- text
		- segments (list of Segment)
	"""
	groups = []
	current_segments = []
	current_text = []

	for i, seg in enumerate(segments):
		current_segments.append(seg)
		current_text.append(seg.text.strip())

		sentence_text = " ".join(current_text)

		is_sentence_end = SENTENCE_END_RE.search(seg.text.strip()) is not None
		is_too_long = len(sentence_text) >= max_chars

		has_long_pause = False
		if i + 1 < len(segments):
			next_seg = segments[i + 1]
			has_long_pause = (next_seg.start - seg.end) >= pause_threshold

		if is_sentence_end or is_too_long or has_long_pause:
			groups.append({
				"text": sentence_text,
				"segments": current_segments[:],
			})
			current_segments.clear()
			current_text.clear()

	if current_segments:
		groups.append({
			"text": " ".join(current_text),
			"segments": current_segments,
		})

	return groups


# 2. Translate full sentences
def translate_sentence_groups(sentence_groups, target_language):
	"""
	Adds translated_text to each sentence group
	"""
	for group in sentence_groups:
		# this should be argos translate
		group["translated_text"] = argos_local.translate(group["text"], target_language)
	return sentence_groups


# 3. Split translated text back into segments
def split_translation_by_duration(sentence_group):
	"""
	sentence_group: dict with keys text, translated_text, segments
	returns: list of dicts with idx, start, end, text
	"""
	segments = sentence_group["segments"]
	translated_text = sentence_group["translated_text"]

	total_duration = sum(seg.end - seg.start for seg in segments)
	words = translated_text.split()

	results = []
	word_index = 0
	total_words = len(words)

	for i, seg in enumerate(segments):
		seg_duration = seg.end - seg.start
		ratio = seg_duration / total_duration if total_duration else 1 / len(segments)

		if i == len(segments) - 1:
			seg_words = words[word_index:]
		else:
			take = max(1, round(total_words * ratio))
			seg_words = words[word_index:word_index + take]
			word_index += take

		results.append({
			"idx": seg.idx,
			"start": seg.start,
			"end": seg.end,
			"text": " ".join(seg_words),
			# "confidence": seg.confidence,
		})

	return results


# 4. Putting it all together
# The output of this feeds directly into the bulk_create.
def translate_segments_preserving_timing(segments, target_language):
	"""
	segments: queryset or list of Segment ordered by idx
	returns: list of translated segment dicts
	"""
	sentence_groups = group_segments_into_sentences(list(segments))
	sentence_groups = translate_sentence_groups(sentence_groups, target_language)

	translated_segments = []
	for group in sentence_groups:
		translated_segments.extend(
			split_translation_by_duration(group)
		)
	return translated_segments


# Sentence grouping from segments
# Used for dubbing to group translated segments into sentences.
# Returns: list of dicts with keys: idx, start_time, end_time, text
def group_segments_into_sentences_for_dubbing(segments, pause_threshold=0.7, max_chars=500):
	"""
	segments: iterable of Segment objects ordered by idx
	returns: list of dicts with keys:
		- idx (1-based sentence index)
		- start_time (start of first segment in the sentence)
		- end_time (end of last segment in the sentence)
		- text (combined segment text)
	"""
	segments = list(segments)
	groups = []
	current_text = []
	sentence_start_time = None
	sentence_end_time = None
	sentence_idx = 0

	for i, seg in enumerate(segments):
		if not current_text:
			sentence_start_time = seg.start

		current_text.append(seg.text.strip())
		sentence_end_time = seg.end
		sentence_text = " ".join(current_text)

		is_sentence_end = SENTENCE_END_RE.search(seg.text.strip()) is not None
		is_too_long = len(sentence_text) >= max_chars

		has_long_pause = False
		if i + 1 < len(segments):
			next_seg = segments[i + 1]
			has_long_pause = (next_seg.start - seg.end) >= pause_threshold

		if is_sentence_end or is_too_long or has_long_pause:
			sentence_idx += 1
			groups.append({
				"idx": sentence_idx,
				"start_time": round(float(sentence_start_time), 3),
				"end_time": round(float(sentence_end_time), 3),
				"text": sentence_text,
			})
			current_text.clear()
			sentence_start_time = None
			sentence_end_time = None

	if current_text:
		sentence_idx += 1
		groups.append({
			"idx": sentence_idx,
			"start_time": round(float(sentence_start_time), 3),
			"end_time": round(float(sentence_end_time), 3),
			"text": " ".join(current_text),
		})

	return groups