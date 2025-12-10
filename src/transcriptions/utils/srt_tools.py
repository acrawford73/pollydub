import re


def parse_srt(text):
	"""Parse SRT format text into structured items."""
	items = []
	blocks = text.strip().split("\n\n")
	
	for block in blocks:
		if not block.strip():
			continue
		
		lines = block.strip().split("\n")
		if len(lines) < 3:
			continue
		
		try:
			idx = int(lines[0].strip())
			timestamp_line = lines[1].strip()
			# Parse timestamp: "00:00:01,000 --> 00:00:03,000"
			if " --> " in timestamp_line:
				start, end = timestamp_line.split(" --> ")
			else:
				continue
			# Text can span multiple lines
			text = "\n".join(lines[2:]).strip()
			
			items.append({"idx": idx, "start": start, "end": end, "text": text})
		except (ValueError, IndexError):
			# Skip malformed blocks
			continue
	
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
	"""Extract only the caption text from SRT, removing index and timestamps.
	Returns caption text separated by empty lines."""
	items = parse_srt(srt_text)
	texts = [it["text"] for it in items]
	return "\n\n".join(texts)


def srt_translate_text_only(srt_text, func):
	items = parse_srt(srt_text)
	translated = func([it["text"] for it in items])
	out_items = []
	for it, txt in zip(items, translated):
		out_items.append({**it, "text": txt})
	return build_srt(out_items)
