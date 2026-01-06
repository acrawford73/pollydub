from django.urls import path, re_path
from . import views


urlpatterns = [

	path('download/', views.DownloadView.as_view(), name='download'),

]