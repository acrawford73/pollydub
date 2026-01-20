from django.urls import path, re_path
from . import views


urlpatterns = [

	path('dictionary/', views.DictionaryListView.as_view(), name='dictionary-list'),
	path('dictionary/<int:pk>/', views.DictionaryDetailView.as_view(), name='dictionary-detail'),
	path('dictionary/create/', views.DictionaryCreateView.as_view(), name='dictionary-create'),
	path('dictionary/<int:pk>/edit/', views.DictionaryUpdateView.as_view(), name='dictionary-update'),
	path('dictionary/<int:pk>/delete/', views.DictionaryDeleteView.as_view(), name='dictionary-delete'),

	path('dictionary/user/', views.DictionaryUserListView.as_view(), name='dictionary-user-list'),
	path('dictionary/user/<int:pk>/', views.DictionaryUserDetailView.as_view(), name='dictionary-user-detail'),
	path('dictionary/user/create/', views.DictionaryUserCreateView.as_view(), name='dictionary-user-create'),
	path('dictionary/user/<int:pk>/edit/', views.DictionaryUserUpdateView.as_view(), name='dictionary-user-update'),
	path('dictionary/user/<int:pk>/delete/', views.DictionaryUserDeleteView.as_view(), name='dictionary-user-delete'),

]
