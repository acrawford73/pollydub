from django.urls import path
from . import views


urlpatterns = [
	path('download/', views.DownloadView.as_view(), name='download'),
	path('download/status/<uuid:download_id>/', views.DownloadStatusJSONView.as_view(), name='download-status-json'),
]