from django.urls import path, re_path
from . import views


urlpatterns = [

	path('dictionary/', views.DictionaryListView.as_view(), name='dictionary-list'),
	path('dictionary/<int:pk>/', views.DictionaryDetailView.as_view(), name='dictionary-detail'),
	path('dictionary/edit/<int:pk>/', views.DictionaryUpdateView.as_view(), name='dictionary-update'),
	path('dictionary/delete/<int:pk>/', views.DictionaryDeleteView.as_view(), name='dictionary-delete'),

]
