from django.urls import path
from . import views


urlpatterns = [

	path('languages/', views.LanguageListView.as_view(), name='language-list'),

	path('languages/fonts/', views.FontListView.as_view(), name='font-list'),
	
	path('languages/fonts/user/', views.UserLanguageFontListView.as_view(), name='user-language-font-list'),
	path('languages/fonts/user/create/', views.LanguageFontUserCreateView.as_view(), name='language-font-user-create'),
	path('languages/fonts/user/<int:pk>/edit/', views.LanguageFontUserUpdateView.as_view(), name='language-font-user-update'),
	path('languages/fonts/user/<int:pk>/delete/', views.LanguageFontUserDeleteView.as_view(), name='language-font-user-delete'),

]
