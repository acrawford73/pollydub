import uuid
from django.urls import path, re_path
from . import views


urlpatterns = [

	path('', views.MediaListView.as_view()),
	path('media-select/', views.MediaSelectView.as_view(), name='media-select'),

	path('media/', views.MediaListView.as_view(), name='media-list'),
	path('media/<uuid:pk>/', views.MediaDetailView.as_view(), name='media-detail'),
	path('media/edit/<uuid:pk>/', views.MediaUpdateView.as_view(), name='media-update'),
	path('media/delete/<uuid:pk>/', views.MediaDeleteView.as_view(), name='media-delete'),
	# Starts video pipeline
	path('media/<uuid:pk>/trigger/', views.MediaTriggerProcessView.as_view(), name='media-trigger'),
	# Status updates
	path('media/status.json', views.MediaTaskStatusJSONView.as_view(), name='media-status-json'),
	#path('media/status/<uuid:pk>/', views.MediaTaskStatusJSONView.as_view(), name='media-status-json'),

	path('api/media/', views.MediaListAPI.as_view(), name='media-list-api'),
	path('api/media/search/', views.MediaListAPISearch.as_view()),
	path('api/media/<uuid:pk>/', views.MediaDetailAPI.as_view(), name='media-detail-api'),
	re_path('^api/media/(?P<status>.+)/$', views.MediaListAPI.as_view()),

]
