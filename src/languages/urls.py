import uuid
from django.urls import path
from . import views


urlpatterns = [

	path('languages/', views.LanguageListView.as_view(), name='language-list'),
	# path('languages/<uuid:pk>/', views.LanguageDetailView.as_view(), name='language-detail'),
	# path('languages/edit/<uuid:pk>/', views.LanguageUpdateView.as_view(), name='language-update'),

]