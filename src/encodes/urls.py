import uuid
from django.urls import path, re_path
from . import views


urlpatterns = [

	# path('encode/', views.EncodeListView.as_view(), name='encode-list'),
	path('encode/<uuid:pk>/', views.EncodeDetailView.as_view(), name='encode-detail'), 
	# path('encode/edit/<uuid:pk>/', views.EncodeUpdateView.as_view(), name='encode-update'),
	path('encode/delete/<uuid:pk>/', views.EncodeDeleteView.as_view(), name='encode-delete'),

	path('encode/<uuid:pk>/queue/captions/', views.EncodeQueueCaptionsView.as_view(), name='encode-queue-captions'),
	path('encode/<uuid:pk>/queue/subtitles/', views.EncodeQueueSubtitlesView.as_view(), name='encode-queue-subtitles'),

	path('encode/status.json', views.EncodeTaskStatusJSONView.as_view(), name='encode-status-json'),
	
]
