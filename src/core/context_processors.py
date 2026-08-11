from django.templatetags.static import static

INDEXABLE_URL_NAMES = frozenset({
	'home',
	'pricing',
	'faq',
	'terms',
	'privacy',
	'license',
	'about',
})

DEFAULT_PAGE_DESCRIPTION = (
	'PollyDub transcribes, translates, and creates video with hard or soft subtitles.'
)

THEME_COLOR = '#212529'


def seo(request):
	url_name = getattr(getattr(request, 'resolver_match', None), 'url_name', None)
	meta_robots = 'index,follow' if url_name in INDEXABLE_URL_NAMES else 'noindex,nofollow'
	canonical_url = request.build_absolute_uri(request.path)
	default_og_image_url = request.build_absolute_uri(static('img/og/pollydub-share.png'))
	return {
		'meta_robots': meta_robots,
		'canonical_url': canonical_url,
		'default_page_description': DEFAULT_PAGE_DESCRIPTION,
		'default_og_image_url': default_og_image_url,
		'theme_color': THEME_COLOR,
		'page_title': '',
		'page_description': '',
	}
