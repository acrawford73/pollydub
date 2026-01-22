import re

SENTENCE_END_RE = re.compile(r"[.!?]\s*$")

class SentenceGroup:
	""" 
	Segments are grouped into sentences based on the presence of a sentence end punctuation mark.
	"""
	def __init__(self):
		self.segments = []
		self.text_parts = []

	def add(self, segment):
		self.segments.append(segment)
		self.text_parts.append(segment.text.strip())

	@property
	def text(self):
		return " ".join(self.text_parts)

	def is_complete(self):
		return SENTENCE_END_RE.search(self.text_parts[-1]) is not None


def group_segments_into_sentences(segments):
	"""
	Group translated segments into sentences.
	"""
	groups = []
	current = SentenceGroup()

	for segment in segments:
		current.add(segment)

		if current.is_complete():
			groups.append(current)
			current = SentenceGroup()

	if current.segments:
		groups.append(current)

	return groups
