import uuid
from django.urls import path
from . import views


urlpatterns = [

	path('translation/<uuid:pk>/trigger/', views.TriggerCaptionTranslateView.as_view(), name='translate-caption-trigger'),
	path('translation/<uuid:pk>/translate/', views.TranslateQueueView.as_view(), name='translate-caption-queue'),
	path('translation/download/<uuid:pk>/', views.TranslatedCaptionsDownload, name='translated-captions-download'),

	path('translation/<uuid:pk>/', views.TranslationDetailView.as_view(), name='translation-detail'),
	path('translation/edit/<uuid:pk>/', views.TranslationUpdateView.as_view(), name='translation-update'),

]