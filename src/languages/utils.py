from .models import Language, LanguageFontUser, Font


def get_font_name_for_user(user, language):
	""" Get the user's subtitle font override if available, otherwise return the language's font. """
	if user is not None:
		override = LanguageFontUser.objects.filter(owner=user, language=language).select_related('font').first()
		if override:
			return override.font.font_name
	if language.font_id:
		return language.font.font_name
	return None
