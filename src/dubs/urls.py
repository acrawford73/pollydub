import uuid
from django.urls import path, re_path
from . import views


urlpatterns = [

	# path('dubs/', views.DubListView.as_view(), name='dub-list'),
	# path('dubs/<uuid:pk>/', views.DubDetailView.as_view(), name='dub-detail'), 
	# path('dubs/update/<uuid:pk>/', views.DubUpdateView.as_view(), name='dub-update'), 
	path('dubs/delete/<uuid:pk>/', views.DubDeleteView.as_view(), name='dub-delete'),

	path('dubs/<uuid:pk>/queue/', views.DubQueueView.as_view(), name='dub-queue'),
	
	path('dub/<uuid:pk>/status.json', views.DubTaskStatusJSONView.as_view(), name='dub-status-json'),
	path('dub/<uuid:pk>/download/preview/', views.DubDownloadPreviewView, name='dub-download-preview'),
	path('dub/<uuid:pk>/download/', views.DubDownloadView, name='dub-download'),
]