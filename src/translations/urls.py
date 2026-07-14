import uuid
from django.urls import path
from . import views


urlpatterns = [

	path('translation/<uuid:pk>/srt/', views.TranslationSRTDetailView.as_view(), name='translation-detail-srt'),
	path('translation/<uuid:pk>/vtt/', views.TranslationVTTDetailView.as_view(), name='translation-detail-vtt'),
	path('translation/<uuid:pk>/text/', views.TranslationTextDetailView.as_view(), name='translation-detail-text'),
	
	# path('translation/edit/<uuid:pk>/', views.TranslationUpdateView.as_view(), name='translation-update'),
	path('translation/delete/<uuid:pk>/', views.TranslationDeleteView.as_view(), name='translation-delete'),

	path('translation/text/', views.TranslationTextView.as_view(), name='translation-text'),
	
	path('translation/<uuid:pk>/confidence/', views.TranslationConfidenceView.as_view(), name='translation-confidence'),
	path('translation/<uuid:pk>/confidence/graph/', views.TranslationConfidenceGraphView.as_view(), name='translation-confidence-graph'),

	path('translation/<uuid:pk>/queue/', views.TranslationQueueView.as_view(), name='translation-queue'),
	path('translation/<uuid:pk>/queue/english/', views.TranslationQueueEnglishView.as_view(), name='translation-queue-english'),
	path('translation/<uuid:pk>/queue/retranslate/', views.TranslationQueueRetranslateView.as_view(), name='translation-queue-retranslate'),

	path('translation/download/<uuid:pk>/srt/', views.TranslationDownloadSRT, name='translation-download-srt'),
	path('translation/download/<uuid:pk>/vtt/', views.TranslationDownloadVTT, name='translation-download-vtt'),
	path('translation/download/<uuid:pk>/text/', views.TranslationDownloadText, name='translation-download-text'),
	path('translation/download/<uuid:pk>/csv/', views.TranslationDownloadCSV, name='translation-download-csv'),
	path('translation/download/<uuid:pk>/docx/', views.TranslationDownloadWord, name='translation-download-docx'),

	path('translation/<uuid:pk>/status.json', views.TranslationTaskStatusJSONView.as_view(), name='translation-status-json'),

	# path('translation/segment/', views.SegmentListView.as_view(), name='translation-segment-list'),
	# path('translation/segment/<int:pk>/', views.SegmentDetailView.as_view(), name='translation-segment-detail'),
	# path('translation/segment/edit/<int:pk>/', views.SegmentUpdateView.as_view(), name='translation-segment-update'),
	# path('translation/segment/delete/<int:pk>/', views.SegmentDeleteView.as_view(), name='translation-segment-delete'),

]