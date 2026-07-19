from django.db.models import Prefetch, Q
from django.shortcuts import render

from dubs.models import Dub
from encodes.models import Encode
from files.models import Media
from ollamaai.models import Summary
from transcriptions.models import Transcription
from translations.models import Translation


INACTIVE = ['Complete', 'Failed']


# Check the system status for any activity
# Return media objects and counts across all users
def system_status(request):
	try:
		active_media_statuses = [s for s in Media.Status.values if s not in ('Ready', 'Failed')]
		active_transcription_statuses = [s for s in Transcription.Status.values if s not in INACTIVE]
		active_translation_statuses = [s for s in Translation.Status.values if s not in INACTIVE]
		active_dub_statuses = [s for s in Dub.Status.values if s not in INACTIVE]
		active_encode_statuses = [s for s in Encode.Status.values if s not in INACTIVE]

		assets = Media.objects.filter(
			Q(status__in=active_media_statuses) |
			Q(captions__status__in=active_transcription_statuses) |
			Q(translations__status__in=active_translation_statuses) |
			Q(dubs__status__in=active_dub_statuses) |
			Q(encodes__status__in=active_encode_statuses)
		).distinct().prefetch_related(
			Prefetch('captions', queryset=Transcription.objects.exclude(status__in=INACTIVE)),
			Prefetch('translations', queryset=Translation.objects.exclude(status__in=INACTIVE)),
			Prefetch('dubs', queryset=Dub.objects.exclude(status__in=INACTIVE)),
			Prefetch('encodes', queryset=Encode.objects.exclude(status__in=INACTIVE)),
		)

		videos_active = assets.filter(media_type=Media.MediaType.VIDEO)
		videos_count = videos_active.count()

		audios_active = assets.filter(media_type=Media.MediaType.AUDIO)
		audios_count = audios_active.count()

		total_count = videos_count + audios_count

		active_summaries = Summary.objects.exclude(
			status__in=[Summary.Status.COMPLETE, Summary.Status.FAILED]
		).select_related('transcription__media')
		summary_count = active_summaries.count()

		return render(request, 'system_status/system_status.html', {
			'videos': videos_active,
			'video_count': videos_count,
			'audios': audios_active,
			'audio_count': audios_count,
			'total_count': total_count,
			'active_summaries': active_summaries,
			'summary_count': summary_count,
			'page_title': 'System Status',
		})
	except Exception as e:
		return render(request, 'system_status/system_status.html', {'error': str(e)})
