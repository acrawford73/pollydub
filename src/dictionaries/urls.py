from django.urls import path, re_path
from . import views


urlpatterns = [

	path('dictionary/', views.DictionaryListView.as_view(), name='dictionary-list'),
	path('dictionary/<int:pk>/', views.DictionaryDetailView.as_view(), name='dictionary-detail'),
	path('dictionary/edit/<int:pk>/', views.DictionaryUpdateView.as_view(), name='dictionary-update'),
	path('dictionary/delete/<int:pk>/', views.DictionaryDeleteView.as_view(), name='dictionary-delete'),

	path('dictionary/user/', views.DictionaryUserListView.as_view(), name='dictionary-user-list'),
	path('dictionary/<int:pk>/user/', views.DictionaryUserDetailView.as_view(), name='dictionary-user-detail'),
	path('dictionary/edit/<int:pk>/user/', views.DictionaryUserUpdateView.as_view(), name='dictionary-user-update'),
	path('dictionary/delete/<int:pk>/user/', views.DictionaryUserDeleteView.as_view(), name='dictionary-user-delete'),

]
