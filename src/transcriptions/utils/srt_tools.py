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


def chunk_words(words, max_chars=40, max_duration=4.0):
	"""
	Segmentation Rules:
	Chunk words into SRT-compatible segments.
	- Max characters per segment: 40
	- Max duration per segment: 4.0 seconds
	- A segment is split into multiple segments if it exceeds the max characters or duration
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
