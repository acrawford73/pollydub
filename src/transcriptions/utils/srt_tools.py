from django.conf import settings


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


def subtitle_segmentation_rules(words, max_chars=settings.WHISPER_SEGMENT_MAX_CHARS, max_duration=settings.WHISPER_SEGMENT_MAX_DURATION):
	"""
	Segmentation Rules:
	Chunk words into SRT-compatible segments.
	A segment is split into multiple segments if it exceeds the max characters or duration.
	Each returned dict includes ``words``: a list of ``{index, start, end, text}``
	(index is 1-based; start/end in seconds; text from the token).
	"""
	segments = []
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


	# # Chop up the segment for readability
	# # This is needed after adding faster-whisper batched pipeline above
	# # Split long segments into readable chunks (max duration per line); keep hyphenated words together

	# MAX_SEGMENT_DURATION = settings.WHISPER_SEGMENT_MAX_DURATION
	# srt_lines = []
	# idx = 1

	# for seg in segments:
	# 	confidence = srt_tools.compute_confidence(seg)
	# 	words = getattr(seg, "words", None)
	# 	if not words:
	# 		# No word timestamps: emit one line per segment
	# 		start, end = seg.start, seg.end
	# 		text = seg.text.strip()
	# 		srt_lines.append({"idx": idx, "start": start, "end": end, "text": text, "confidence": confidence, "words": []})
	# 		logger.debug(f"Transcribe segment={idx}|{srt_tools.format_ts(start)}|{srt_tools.format_ts(end)}|{confidence}|{text}|, media={media_id}, user={user_id}")
	# 		idx += 1
	# 		continue

	# 	words_list = list(words)
	# 	current_words = []
	# 	start_time = None
	# 	i = 0
	# 	while i < len(words_list):
	# 		word = words_list[i]
	# 		if start_time is None:
	# 			start_time = word.start
	# 		current_words.append(word)
	# 		if word.end - start_time >= MAX_SEGMENT_DURATION and current_words:
	# 			# Don't end chunk with a lone hyphen: pull in following word(s) so hyphenated words stay together
	# 			while current_words and current_words[-1].word.strip() == "-":
	# 				if i + 1 < len(words_list):
	# 					i += 1
	# 					current_words.append(words_list[i])
	# 				else:
	# 					break
	# 			# Don't break before a word that starts with hyphen (e.g. '-renowned' after 'world')
	# 			while i + 1 < len(words_list) and words_list[i + 1].word.strip().startswith("-"):
	# 				i += 1
	# 				current_words.append(words_list[i])
	# 			end_time = current_words[-1].end
	# 			text = srt_tools.join_words_for_srt(current_words)
	# 			srt_lines.append({
	# 				"idx": idx,
	# 				"start": start_time,
	# 				"end": end_time,
	# 				"text": text,
	# 				"confidence": confidence,
	# 				"words": [{"text": w.word.strip()[:100], "start": w.start, "end": w.end} for w in current_words if w.end is not None and w.start is not None and w.end > w.start],
	# 			})
	# 			logger.debug(f"Transcribe segment={idx}|{srt_tools.format_ts(start_time)}|{srt_tools.format_ts(end_time)}|{confidence}|{text}|, media={media_id}, user={user_id}")
	# 			idx += 1
	# 			current_words = []
	# 			start_time = None
	# 		i += 1

	# 	if current_words:
	# 		end_time = current_words[-1].end
	# 		text = srt_tools.join_words_for_srt(current_words)
	# 		srt_lines.append({
	# 			"idx": idx,
	# 			"start": start_time,
	# 			"end": end_time,
	# 			"text": text,
	# 			"confidence": confidence,
	# 			"words": [{"text": w.word.strip()[:100], "start": w.start, "end": w.end} for w in current_words if w.end is not None and w.start is not None and w.end > w.start],
	# 		})
	# 		logger.debug(f"Transcribe segment={idx}|{srt_tools.format_ts(start_time)}|{srt_tools.format_ts(end_time)}|{confidence}|{text}|, media={media_id}, user={user_id}")
	# 		idx += 1

	# return srt_lines
