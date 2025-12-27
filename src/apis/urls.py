import os
import uuid
from django.urls import path, include, re_path
#from rest_framework.urlpatterns import format_suffix_patterns

from rest_framework.authtoken import views as authtoken_views
# from rest_framework.routers import DefaultRouter
# from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

# from drf_yasg import openapi
# from drf_yasg.views import get_schema_view

from django.conf import settings

from . import views

# router = DefaultRouter()
# router.register("tags", TagViewSet)
# router.register("posts", PostViewSet)


# schema_view = get_schema_view(
#     openapi.Info(
#         title="PollyDub API",
#         default_version="v1",
#         description="API for PollyDub",
#     ),
#     url=f"http://{settings.INTERNAL_IPS[0]}:8000/api/",
#     public=True,
# )

urlpatterns = [

	path('auth/', include('rest_framework.urls')),
	path('token-auth/', authtoken_views.obtain_auth_token),
	#path("jwt/", TokenObtainPairView.as_view(), name="jwt_obtain_pair"),
	#path("jwt/refresh/", TokenRefreshView.as_view(), name="jwt_refresh"),

	# Enable this for Swagger browsable API
	# path('api/swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),

	#path("", include(router.urls)),
	#path("posts/by-time/<str:period_name>/", PostViewSet.as_view({"get": "list"}), name="posts-by-time",),

	# path('api/languages/', views.LanguageListAPI.as_view(), name='language-api'),

	# path('api/media/<uuid:pk>', views.MediaDetailAPI.as_view(), name='media-detail-api'),

	path('api/media/', views.MediaListAPI.as_view(), name='media-list-api'),
	path('api/media/<uuid:pk>/', views.MediaDetailAPI.as_view(), name='media-detail-api'),
	path('api/media/<uuid:pk>/status/', views.MediaStatusAPI.as_view(), name='media-status-api'),
	path('api/media/format/', views.MediaFormatAPI.as_view(), name='media-format-api'),
#	path('api/media/search/', views.MediaListAPISearch.as_view()),
	re_path('^api/media/(?P<status>.+)/$', views.MediaListAPI.as_view()),

	path('api/transcriptions/', views.TranscriptionListAPI.as_view(), name='transcription-list-api'),
	path('api/transcriptions/<uuid:pk>/', views.TranscriptionDetailAPI.as_view(), name='transcription-detail-api'),
	path('api/transcriptions/<uuid:pk>/status/', views.TranscriptionStatusAPI.as_view(), name='transcription-status-api'),
	
	path('api/translations/', views.TranslationListAPI.as_view(), name='translation-list-api'),
	path('api/translations/<uuid:pk>/', views.TranslationDetailAPI.as_view(), name='translation-detail-api'),
	path('api/translations/<uuid:pk>/status/', views.TranslationStatusAPI.as_view(), name='translation-status-api'),

	path('api/encodes/', views.EncodeListAPI.as_view(), name='encode-list-api'),
	path('api/encodes/<uuid:pk>/', views.EncodeDetailAPI.as_view(), name='encode-detail-api'),
	path('api/encodes/<uuid:pk>/status/', views.EncodeStatusAPI.as_view(), name='encode-status-api'),

	path('api/languages/', views.LanguageListAPI.as_view(), name='languages-list-api'),

	path('api/uploads/', views.ChunkedUploadListAPI.as_view(), name='upload-list-api'),
	path('api/uploads/<uuid:pk>/', views.ChunkedUploadDetailAPI.as_view(), name='upload-detail-api'),
	path('api/uploads/<uuid:pk>/status/', views.ChunkedUploadStatusAPI.as_view(), name='upload-status-api'),

]

# # Avoids using ending '/' on a URL
# # urlpatterns = format_suffix_patterns(urlpatterns)
# # ^ causes issues with swagger and routers so don't use it
