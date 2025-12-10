import re

SRT_BLOCK_RE = re.compile(r"(\d+)\s+(\d{2}:\d{2}:\d{2},\d{3})\s-->\s(\d{2}:\d{2}:\d{2},\d{3})\s+(.*?)\s*(?=\n\d+\n|\Z)", re.S)


def parse_srt(text):
	items = []
	for m in SRT_BLOCK_RE.finditer(text.strip() + "\n"):
		idx, start, end, body = m.groups()
		items.append({"idx": int(idx), "start": start, "end": end, "text": body.strip()})
		print(idx + "|" + start + "|" + end + "|" + body)
	return items


def build_srt(items):
	lines = []
	for i, it in enumerate(items, start=1):
		lines.append(f"{i}")
		lines.append(f"{it['start']} --> {it['end']}")
		lines.append(it["text"])
		lines.append("")
	return "\n".join(lines)


def build_srt_raw(srt_text):
	items = parse_srt(srt_text)
	lines = []
	for i, it in enumerate(items, start=1):
		lines.append(it["text"])
		#print(it["text"])
		lines.append("")
	return "\n".join(lines)

# def build_srt_raw(srt_text):
# 	"""Extract only the caption text from SRT, removing index and timestamps.
# 	Returns caption text separated by empty lines."""
# 	items = parse_srt(srt_text)
# 	texts = [it["text"] for it in items]
# 	return "\n\n".join(texts)


def srt_translate_text_only(srt_text, func):
	items = parse_srt(srt_text)
	translated = func([it["text"] for it in items])
	out_items = []
	for it, txt in zip(items, translated):
		out_items.append({**it, "text": txt})
	return build_srt(out_items)
