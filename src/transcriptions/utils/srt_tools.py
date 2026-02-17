# Functions for SRT data


# SRT time format as H:M:S,mmm
# Leading zeros preserved
def format_ts(t):
	h = int(t // 3600)
	m = int((t % 3600) // 60)
	s = int(t % 60)
	ms = int((t - int(t)) * 1000)
	return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# not used but might be useful
def build_srt(items):
	lines = []
	for i, it in enumerate(items, start=1):
		lines.append(f"{i}")
		lines.append(f"{it['start']} --> {it['end']}")
		lines.append(it["text"])
		lines.append("")
	return "\n".join(lines)


###

import re
SENTENCE_END_RE = re.compile(r"[.!?]$")

def group_segments_into_sentences(segments, pause_threshold=0.7, max_chars=200):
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


def translate_sentence_groups(sentence_groups, target_language):
    """
    Adds translated_text to each sentence group
    """
    for group in sentence_groups:
        group["translated_text"] = translate_local.translate(
            group["text"],
            target_language,
        )
    return sentence_groups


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
            "confidence": seg.confidence,
        })

    return results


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
