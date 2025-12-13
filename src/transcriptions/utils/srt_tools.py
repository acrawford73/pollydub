import re


SRT_BLOCK_RE = re.compile(r"(\d+)\n\n(\d{2}:\d{2}:\d{2},\d{3})\s-->\s(\d{2}:\d{2}:\d{2},\d{3})\n\n(.*?)(?=\n\n{2}\d+\n\n|\Z)", re.S)

def parse_srt(srt_text):
	""" Turn the SRT data into a list of items."""
	item_list = []
	for m in SRT_BLOCK_RE.finditer(srt_text.strip()):
		idx, start, end, body = m.groups()
		item_list.append({"idx": int(idx), "start": start, "end": end, "text": body.strip()})
	return item_list


SRT_BLOCK_RE_DB = re.compile(r"(\d+)\r\n(\d{2}:\d{2}:\d{2},\d{3})\s-->\s(\d{2}:\d{2}:\d{2},\d{3})\r\n(.*?)(?=\r\n{2}\d+\r\n|\Z)", re.S)

def parse_srt_db(srt_text):
	""" Turn the SRT text from DB into a list of items."""
	item_list = []
	for m in SRT_BLOCK_RE_DB.finditer(srt_text.strip()):
		idx, start, end, body = m.groups()
		item_list.append({"idx": int(idx), "start": start, "end": end, "text": body.strip()})
	return item_list


def build_srt(items):
	lines = []
	for i, it in enumerate(items, start=1):
		lines.append(f"{i}")
		lines.append(f"{it['start']} --> {it['end']}")
		lines.append(it["text"])
		lines.append("")
	return "\n".join(lines)


def build_srt_text_task(items):
	"""
	Extract only the caption text from SRT, removing index and timestamps.
	Returns caption text separated by empty lines.
	Called from: transcribe_captions_task
	"""
	lines = []
	for i, it in enumerate(items, start=1):
		lines.append(it["text"])
		lines.append("")
	return "\n".join(lines)


def build_srt_text_view(srt_text):
	"""
	Extract only the caption text from SRT, removing index and timestamps.
	Returns caption text separated by empty lines.
	Called from: TranscriptionDownloadText
	"""
	parsed_items = parse_srt_db(srt_text)
	lines = []
	for i, it in enumerate(parsed_items, start=1):
		lines.append(it["text"])
		print("DEBUG: text =", it["text"])
		lines.append("")
	return "\n".join(lines)


def srt_translate_text_only(srt_text, func):
	items = parse_srt(srt_text)
	translated = func([it["text"] for it in items])
	out_items = []
	for it, txt in zip(items, translated):
		out_items.append({**it, "text": txt})
	return build_srt(out_items)



def format_ts(t):
	h = int(t // 3600)
	m = int((t % 3600) // 60)
	s = int(t % 60)
	ms = int((t - int(t)) * 1000)
	return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# def format_ts(seconds):
# 	""" Format seconds to SRT timestamp format (HH:MM:SS,mmm)."""
# 	s = seconds
# 	# Extract milliseconds: multiply fractional part by 1000 and round to handle precision
# 	# Since seconds is already rounded to 3 decimals, this should give exact milliseconds
# 	ms = int(round((seconds % 1) * 1000))
# 	# Ensure milliseconds are in valid range (0-999) for SRT format
# 	milliseconds = milliseconds % 1000
# 	hours, remainder = divmod(int(seconds), 3600)
# 	minutes, seconds = divmod(remainder, 60)
# 	return f"{hours:02}:{minutes:02}:{seconds:02},{milliseconds:03}"
