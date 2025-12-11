import re

SRT_BLOCK_RE = re.compile(r"(\d+)\r\n(\d{2}:\d{2}:\d{2},\d{3})\s-->\s(\d{2}:\d{2}:\d{2},\d{3})\r\n(.*?)(?=\r\n{2}\d+\r\n|\Z)", re.S)


def parse_srt(text):
	items = []
	for m in SRT_BLOCK_RE.finditer(text.strip() + "\n"):
		idx, start, end, body = m.groups()
		items.append({"idx": int(idx), "start": start, "end": end, "text": body.strip()})
	return items


def build_srt(items):
	lines = []
	for i, it in enumerate(items, start=1):
		lines.append(f"{i}")
		lines.append(f"{it['start']} --> {it['end']}")
		lines.append(it["text"])
		lines.append("")
	return "\n".join(lines)


def srt_translate_text_only(srt_text, func):
	items = parse_srt(srt_text)
	translated = func([it["text"] for it in items])
	out_items = []
	for it, txt in zip(items, translated):
		out_items.append({**it, "text": txt})
	return build_srt(out_items)


def srt_timestamp(seconds: float) -> str:
	# returns "HH:MM:SS,mmm"
	ms = int((seconds - int(seconds)) * 1000)
	h = int(seconds // 3600)
	m = int((seconds % 3600) // 60)
	s = int(seconds % 60)
	return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def segments_to_srt(segments: list) -> str:
	"""segments: list of dicts with 'start', 'end', 'text' keys (as whisper outputs)."""
	lines = []
	for i, seg in enumerate(segments, start=1):
		start_ts = srt_timestamp(seg["start"])
		end_ts = srt_timestamp(seg["end"])
		text = seg["text"].strip()
		lines.append(str(i))
		lines.append(f"{start_ts} --> {end_ts}")
		lines.append(text)
		lines.append("")  # blank line
	return "\n".join(lines)
