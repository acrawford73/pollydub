def redistribute_text(translated_text, segments):
	"""
	Redistribute translated text to segments based on the original lengths of the segments.
	"""
	original_lengths = [len(s.text) for s in segments]
	total = sum(original_lengths)

	output = []
	cursor = 0

	for i, seg in enumerate(segments):
		if i == len(segments) - 1:
			output.append(translated_text[cursor:].strip())
			break

		ratio = original_lengths[i] / total
		cut = cursor + int(len(translated_text) * ratio)
		output.append(translated_text[cursor:cut].strip())
		cursor = cut

	return output
