import uuid
from django.urls import path, re_path
from . import views


urlpatterns = [

	path('transcription/', views.TranscriptionListView.as_view(), name='transcription-list'),
	path('transcription/<uuid:pk>/', views.TranscriptionDetailView.as_view(), name='transcription-detail'),
	path('transcription/raw/<uuid:pk>/', views.TranscriptionDetailRawView.as_view(), name='transcription-detail-raw'),
	path('transcription/edit/<uuid:pk>/', views.TranscriptionUpdateView.as_view(), name='transcription-update'),
	path('transcription/delete/<uuid:pk>/', views.TranscriptionDeleteView.as_view(), name='transcription-delete'),
	path('transcription/download/<uuid:pk>/', views.TranscriptionDownload, name='transcription-download'),
	path('transcription/download/raw/<uuid:pk>/', views.TranscriptionDownloadRaw, name='transcription-download-raw'),

]