import uuid
from django.urls import path, re_path
from . import views


urlpatterns = [

	# path('encode/', views.EncodeListView.as_view(), name='encode-list'),
	# path('encode/<uuid:pk>/', views.EncodeDetailView.as_view(), name='encode-detail'), 
	path('encode/delete/<uuid:pk>/', views.EncodeDeleteView.as_view(), name='encode-delete'),

	# For Transcriptions
	path('encode/<uuid:pk>/queue/transcription/hardsub/', views.EncodeQueueTranscriptionHardSubView.as_view(), name='encode-queue-transcription-hardsub'),
	path('encode/<uuid:pk>/queue/transcription/softsub/', views.EncodeQueueTranscriptionSoftSubView.as_view(), name='encode-queue-transcription-softsub'),

	# For Translations
	path('encode/<uuid:pk>/queue/translation/hardsub/', views.EncodeQueueTranslationHardSubView.as_view(), name='encode-queue-translation-hardsub'),
	path('encode/<uuid:pk>/queue/translation/softsub/', views.EncodeQueueTranslationSoftSubView.as_view(), name='encode-queue-translation-softsub'),
	path('encode/<uuid:pk>/queue/translation/multisub/', views.EncodeQueueTranslationMultiSubView.as_view(), name='encode-queue-translation-multisub'),

	# For Translations with Dubs
	path('encode/<uuid:pk>/queue/translation/hardsub/dub/', views.EncodeQueueTranslationHardSubDubView.as_view(), name='encode-queue-translation-hardsub-dub'),
	path('encode/<uuid:pk>/queue/translation/softsub/dub/', views.EncodeQueueTranslationSoftSubDubView.as_view(), name='encode-queue-translation-softsub-dub'),
	path('encode/<uuid:pk>/queue/translation/multisub/dub/', views.EncodeQueueTranslationMultiSubDubView.as_view(), name='encode-queue-translation-multisub-dub'),

	path('encode/<uuid:pk>/download/', views.EncodeDownloadView.as_view(), name='encode-download'),
	path('encode/<uuid:pk>/status.json', views.EncodeTaskStatusJSONView.as_view(), name='encode-status-json'),

]
