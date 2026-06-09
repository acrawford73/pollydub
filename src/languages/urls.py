from django.urls import path
from . import views


urlpatterns = [

	path('languages/', views.LanguageListView.as_view(), name='language-list'),

	path('languages/fonts/', views.FontListView.as_view(), name='font-list'),
	
	path('languages/fonts/user/', views.UserLanguageFontListView.as_view(), name='user-language-font-list'),
	path('languages/fonts/user/create/', views.UserLanguageFontCreateView.as_view(), name='user-language-font-create'),
	path('languages/fonts/user/<int:pk>/edit/', views.UserLanguageFontUpdateView.as_view(), name='user-language-font-update'),
	path('languages/fonts/user/<int:pk>/delete/', views.UserLanguageFontDeleteView.as_view(), name='user-language-font-delete'),

]
