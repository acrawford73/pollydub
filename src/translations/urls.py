import uuid
from django.urls import path
from . import views


urlpatterns = [

	path('translation/<uuid:pk>/trigger/', views.TriggerCaptionTranslationView.as_view(), name='translation-caption-trigger'),
	path('translation/<uuid:pk>/translate/', views.TranslationQueueView.as_view(), name='translation-caption-queue'),
	path('translation/download/<uuid:pk>/', views.TranslationCaptionsDownload, name='translation-captions-download'),

	path('translation/<uuid:pk>/', views.TranslationDetailView.as_view(), name='translation-detail'),
	path('translation/edit/<uuid:pk>/', views.TranslationUpdateView.as_view(), name='translation-update'),
	path('translation/delete/<uuid:pk>/', views.TranslationDeleteView.as_view(), name='translation-delete'),

]