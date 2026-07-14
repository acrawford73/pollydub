import uuid
from django.urls import path, re_path
from . import views


urlpatterns = [

	# path('transcription/', views.TranscriptionListView.as_view(), name='transcription-list'),
	path('transcription/<uuid:pk>/srt/', views.TranscriptionSRTDetailView.as_view(), name='transcription-detail-srt'),
	path('transcription/<uuid:pk>/vtt/', views.TranscriptionVTTDetailView.as_view(), name='transcription-detail-vtt'),
	path('transcription/<uuid:pk>/text/', views.TranscriptionTextDetailView.as_view(), name='transcription-detail-text'),
	# path('transcription/edit/<uuid:pk>/', views.TranscriptionUpdateView.as_view(), name='transcription-update'),
	# path('transcription/delete/<uuid:pk>/', views.TranscriptionDeleteView.as_view(), name='transcription-delete'),
	path('transcription/<uuid:pk>/confidence/', views.TranscriptionConfidenceView.as_view(), name='transcription-confidence'),
	path('transcription/<uuid:pk>/confidence/graph/', views.TranscriptionConfidenceGraphView.as_view(), name='transcription-confidence-graph'),

	path('transcription/<uuid:pk>/queue/', views.TranscriptionQueueView.as_view(), name='transcription-queue'),
	
	path('transcription/download/<uuid:pk>/srt/', views.TranscriptionDownloadSRT, name='transcription-download-srt'),
	path('transcription/download/<uuid:pk>/vtt/', views.TranscriptionDownloadVTT, name='transcription-download-vtt'),
	path('transcription/download/<uuid:pk>/text/', views.TranscriptionDownloadText, name='transcription-download-text'),
	path('transcription/download/<uuid:pk>/csv/', views.TranscriptionDownloadCSV, name='transcription-download-csv'),
	path('transcription/download/<uuid:pk>/docx/', views.TranscriptionDownloadWord, name='transcription-download-docx'),

	path('transcription/<uuid:pk>/status.json', views.TranscriptionTaskStatusJSONView.as_view(), name='transcription-status-json'),
	
	# path('segment/', views.SegmentListView.as_view(), name='segment-list'),
	# path('segment/<int:pk>/', views.SegmentDetailView.as_view(), name='segment-detail'),
	# path('segment/edit/<int:pk>/', views.SegmentUpdateView.as_view(), name='segment-update'),
	# path('segment/delete/<int:pk>/', views.SegmentDeleteView.as_view(), name='segment-delete'),

]