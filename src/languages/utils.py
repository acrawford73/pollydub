from .models import Language, LanguageFontUser, Font


def get_font_name_for_user(user, language):
	""" Get the user's subtitle font override if available, otherwise return the language's font. """
	if user is not None:
		override = LanguageFontUser.objects.filter(owner=user, language=language).select_related('font').first()
		if override:
			return f"{override.font.font_name} {override.font.font_style.style if override.font.font_style else ''}"
	if language.font_id:
		return f"{language.font.font_name} {language.font.font_style.style if language.font.font_style else ''}"
	return None
