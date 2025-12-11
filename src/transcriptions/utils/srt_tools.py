import re

SRT_BLOCK_RE = re.compile(r"(\d+)\s+(\d{2}:\d{2}:\d{2},\d{3})\s-->\s(\d{2}:\d{2}:\d{2},\d{3})\s+(.*?)\s*(?=\n\d+\n|\Z)", re.S)

#SRT_BLOCK_RE = re.compile(r"(\d+)\n(\d{2}:\d{2}:\d{2},\d{3})\s-->\s(\d{2}:\d{2}:\d{2},\d{3})\n(.*?)(?=\n\n\d+\n|\Z)", re.S)


def parse_srt(srt_text):
	""" Turn the SRT text into a list of items."""
	parsed_items = []
	#for m in SRT_BLOCK_RE.finditer(text.strip() + "\n\n"):
	for m in SRT_BLOCK_RE.finditer(srt_text.strip()):
		idx, start, end, body = m.groups()
		parsed_items.append({"idx": int(idx), "start": start, "end": end, "text": body.strip()})
		print(f"{idx}|{start}|{end}|{body}")
	return parsed_items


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
	parsed_items = []
	#for m in SRT_BLOCK_RE.finditer(srt_text.strip() + "\n\n"):
	for m in SRT_BLOCK_RE.finditer(srt_text.strip()):
		idx, start, end, body = m.groups()
		parsed_items.append({"idx": int(idx), "start": start, "end": end, "text": body.strip()})
		print(f"{idx}|{start}|{end}|{body}")

	print("DEBUG: items =", parsed_items)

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
