from django.urls import path, re_path
from . import views


urlpatterns = [

	path('download/', views.DownloadView.as_view(), name='download'),
	path('download/status/', views.DownloadStatusView.as_view(), name='download-status'),
	path('download/complete/', views.DownloadCompleteView.as_view(), name='download-complete'),

]