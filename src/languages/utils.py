from .models import LanguageFontUser


def get_font_name_for_user(user, language):
	if user is not None:
		override = LanguageFontUser.objects.filter(owner=user, language=language).select_related('font').first()
		if override:
			return override.font.font_name
	if language.font_id:
		return language.font.font_name
	return None
