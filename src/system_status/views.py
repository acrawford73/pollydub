from django.shortcuts import render

from files.models import Media


# Check the system status for any activity
# Return media objects and counts across all users
def system_status(request):
	try:
		assets = Media.objects.all().exclude(status__in=[Media.Status.COMPLETE, Media.Status.READY, Media.Status.FAILED])

		videos_active = []
		videos_count = 0
		videos_active = assets.filter(media_type='video')
		videos_count = videos_active.count()

		audios_active = []
		audios_count = 0
		audios_active = assets.filter(media_type='audio')
		audios_count = audios_active.count()
		total_count = videos_count + audios_count
		
		# videos_active = Media.objects.filter(media_type='video').exclude(status__in=[Media.Status.COMPLETE, Media.Status.READY, Media.Status.FAILED])
		# videos_count = len(videos_active)
		# audios_active = Media.objects.filter(media_type='audio').exclude(status__in=[Media.Status.COMPLETE, Media.Status.READY, Media.Status.FAILED])
		# audios_count = len(audios_active)
		# total_count = videos_count + audios_count
		
		return render(request, 'system_status/system_status.html', {
			'videos': videos_active,
			'video_count': videos_count,
			'audios': audios_active,
			'audio_count': audios_count,
			'total_count': total_count,
			'page_title': 'System Status',
		})
	except Exception as e:
		return render(request, 'system_status/system_status.html', {'error': str(e)})

