# import re

# SRT_BLOCK_RE = re.compile(r"(\d+)\n\n(\d{2}:\d{2}:\d{2},\d{3})\s-->\s(\d{2}:\d{2}:\d{2},\d{3})\n\n(.*?)(?=\n\n{2}\d+\n\n|\Z)", re.S)

# def parse_srt(srt_text):
# 	""" Turn the SRT data into a list of items."""
# 	item_list = []
# 	for m in SRT_BLOCK_RE.finditer(srt_text.strip()):
# 		idx, start, end, body = m.groups()
# 		item_list.append({"idx": int(idx), "start": start, "end": end, "text": body.strip()})
# 	return item_list


# SRT_BLOCK_RE_DB = re.compile(r"(\d+)\r\n(\d{2}:\d{2}:\d{2},\d{3})\s-->\s(\d{2}:\d{2}:\d{2},\d{3})\r\n(.*?)(?=\r\n{2}\d+\r\n|\Z)", re.S)

# def parse_srt_db(srt_text):
# 	""" Turn the SRT text from DB into a list of items."""
# 	item_list = []
# 	for m in SRT_BLOCK_RE_DB.finditer(srt_text.strip()):
# 		idx, start, end, body = m.groups()
# 		item_list.append({"idx": int(idx), "start": start, "end": end, "text": body.strip()})
# 	return item_list


def build_srt(items):
	lines = []
	for i, it in enumerate(items, start=1):
		lines.append(f"{i}")
		lines.append(f"{it['start']} --> {it['end']}")
		lines.append(it["text"])
		lines.append("")
	return "\n".join(lines)


def format_ts(t):
	h = int(t // 3600)
	m = int((t % 3600) // 60)
	s = int(t % 60)
	ms = int((t - int(t)) * 1000)
	# Add leading zeros if =0, <10, <100
	# if ms == 0:
	# 	ms = "000"
	# elif ms < 10:
	# 	ms = f"00{ms}"
	# elif ms < 100:
	# 	ms = f"0{ms}"
	# else:
	# 	ms = f"{ms:03d}"
	return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
