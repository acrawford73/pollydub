import uuid
from django.urls import path, re_path
from . import views


urlpatterns = [

	path('upload/', views.ChunkedUploadPageView.as_view(), name='chunked-upload-page'),
	path('api/chunked-upload/init/', views.ChunkedUploadInitView.as_view(), name='chunked-upload-init'),
	path('api/chunked-upload/<uuid:upload_id>/chunk/', views.ChunkedUploadView.as_view(), name='chunked-upload-chunk'),
	path('api/chunked-upload/<uuid:upload_id>/status/', views.ChunkedUploadStatusView.as_view(), name='chunked-upload-status'),
	path('api/chunked-upload/<uuid:upload_id>/complete/', views.ChunkedUploadCompleteView.as_view(), name='chunked-upload-complete'),
	path('api/chunked-upload/<uuid:upload_id>/cancel/', views.ChunkedUploadCancelView.as_view(), name='chunked-upload-cancel'),

]
