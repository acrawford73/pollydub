from dictionaries.models import NoBreakAfter


def no_break_after_check(segments_text, language):
	"""
	Replace ". " with ".\r\n" to put each sentence on its own line, except
	where the period belongs to a NoBreakAfter item (e.g. "Mr.", "e.g.").
	Mask each "{item} " with a sentinel containing no ". ", run the global
	replace, then restore. Longest items first so overlapping tokens
	(e.g. "e.g." vs "g.") mask correctly.
	"""
	no_break_after_list = list(NoBreakAfter.objects.filter(language=language).values_list('item', flat=True))
	if no_break_after_list:
		placeholders = {}
		for i, item in enumerate(sorted(no_break_after_list, key=len, reverse=True)):
			placeholder = f"\x00NOBRK{i}\x00"
			placeholders[placeholder] = item
			segments_text = segments_text.replace(f"{item} ", f"{placeholder} ")

		segments_text = segments_text.replace(". ", ".\r\n")
		for placeholder, item in placeholders.items():
			segments_text = segments_text.replace(placeholder, item)
		return segments_text
	else:
		return segments_text.replace(". ", ".\r\n")
