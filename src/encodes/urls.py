import uuid
from django.urls import path, re_path
from . import views


urlpatterns = [

	# path('encode/', views.EncodeListView.as_view(), name='encode-list'),
	path('encode/<uuid:pk>/', views.EncodeDetailView.as_view(), name='encode-detail'), 
	# path('encode/edit/<uuid:pk>/', views.EncodeUpdateView.as_view(), name='encode-update'),
	path('encode/delete/<uuid:pk>/', views.EncodeDeleteView.as_view(), name='encode-delete'),

	# For Transcriptions
	path('encode/<uuid:pk>/queue/transcription/captions/', views.EncodeQueueTranscriptionCaptionsView.as_view(), name='encode-queue-transcription-captions'),
	path('encode/<uuid:pk>/queue/transcription/subtitles/', views.EncodeQueueTranscriptionSubtitlesView.as_view(), name='encode-queue-transcription-subtitles'),

	# For Translations
	path('encode/<uuid:pk>/queue/translation/captions/', views.EncodeQueueTranslationCaptionsView.as_view(), name='encode-queue-translation-captions'),
	path('encode/<uuid:pk>/queue/translation/subtitles/', views.EncodeQueueTranslationSubtitlesView.as_view(), name='encode-queue-translation-subtitles'),

	path('encode/status.json', views.EncodeTaskStatusJSONView.as_view(), name='encode-status-json'),
	
]
