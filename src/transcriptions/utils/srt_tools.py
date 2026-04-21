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


def chunk_words(words, max_chars=42, max_duration=4.5):
	"""
	Segmentation Rules:
	Chunk words into SRT-compatible segments.
	A segment is split into multiple segments if it exceeds the max characters or duration
	"""
	chunks = []
	current = []
	start_time = None

	for w in words:
		if "start" not in w or "end" not in w:
			continue

		if start_time is None:
			start_time = w["start"]

		current.append(w)
		text = " ".join([x["word"] for x in current])

		duration = w["end"] - start_time

		if len(text) >= max_chars or duration >= max_duration:
			chunks.append({
				"start": start_time,
				"end": w["end"],
				"text": text
			})
			current = []
			start_time = None

	if current:
		chunks.append({
			"start": current[0]["start"],
			"end": current[-1]["end"],
			"text": " ".join([x["word"] for x in current])
		})

	return chunks
