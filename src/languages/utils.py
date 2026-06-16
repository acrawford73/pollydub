from .models import Language, LanguageFontUser, Font


def get_font_settings_for_user(user, language):
	"""
	Return HardSub font settings for a user and language.
	Uses the user's font override when present, otherwise the language default font.
	Returns (font_name, font_style, font_size).
	"""
	if user is not None:
		override = LanguageFontUser.objects.filter(owner=user, language=language).select_related('font', 'font__font_style', 'font_style').first()
		if override:
			font_style = override.font_style or override.font.font_style
			return (
				override.font.font_name,
				font_style.style if font_style else '',
				override.font_size,
			)
	if language.font_id:
		font = language.font
		return (
			font.font_name,
			font.font_style.style if font.font_style else '',
			font.font_size,
		)
	return None, '', 24


def get_font_name_for_user(user, language):
	""" Get the user's subtitle font override if available, otherwise return the language's font. """
	font_name, font_style, _font_size = get_font_settings_for_user(user, language)
	if not font_name:
		return None
	return f"{font_name} {font_style}".strip()
