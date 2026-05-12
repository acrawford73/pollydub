import uuid
from django.urls import path, re_path
from . import views


urlpatterns = [

	# path('dubs/', views.DubListView.as_view(), name='dub-list'),
	# path('dubs/<uuid:pk>/', views.DubDetailView.as_view(), name='dub-detail'), 
	# path('dubs/delete/<uuid:pk>/', views.DubDeleteView.as_view(), name='dub-delete'),

	path('dubs/<uuid:pk>/queue/', views.DubQueueView.as_view(), name='dub-queue'),

	path('dubs/<uuid:pk>/trigger/', views.DubTriggerProcessView.as_view(), name='dub-trigger'),
	
	# path('dubs/status.json', views.DubTaskStatusJSONView.as_view(), name='dub-status-json'),
	
]
