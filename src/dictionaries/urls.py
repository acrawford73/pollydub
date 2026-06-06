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

	path('conjunction/', views.ConjunctionListView.as_view(), name='conjunction-list'),
	path('conjunction/<int:pk>/', views.ConjunctionDetailView.as_view(), name='conjunction-detail'),
	path('conjunction/create/', views.ConjunctionCreateView.as_view(), name='conjunction-create'),
	path('conjunction/<int:pk>/edit/', views.ConjunctionUpdateView.as_view(), name='conjunction-update'),
	path('conjunction/<int:pk>/delete/', views.ConjunctionDeleteView.as_view(), name='conjunction-delete'),

	path('nobreakafter/', views.NoBreakAfterListView.as_view(), name='nobreakafter-list'),
	path('nobreakafter/<int:pk>/', views.NoBreakAfterDetailView.as_view(), name='nobreakafter-detail'),
	path('nobreakafter/create/', views.NoBreakAfterCreateView.as_view(), name='nobreakafter-create'),
	path('nobreakafter/<int:pk>/edit/', views.NoBreakAfterUpdateView.as_view(), name='nobreakafter-update'),
	path('nobreakafter/<int:pk>/delete/', views.NoBreakAfterDeleteView.as_view(), name='nobreakafter-delete'),
	
	path('interjection/', views.InterjectionListView.as_view(), name='interjection-list'),
	path('interjection/<int:pk>/', views.InterjectionDetailView.as_view(), name='interjection-detail'),
	path('interjection/create/', views.InterjectionCreateView.as_view(), name='interjection-create'),
	path('interjection/<int:pk>/edit/', views.InterjectionUpdateView.as_view(), name='interjection-update'),
	path('interjection/<int:pk>/delete/', views.InterjectionDeleteView.as_view(), name='interjection-delete'),

	path('profanity-phrase/', views.ProfanityPhraseListView.as_view(), name='profanityphrase-list'),
	path('profanity-phrase/<int:pk>/', views.ProfanityPhraseDetailView.as_view(), name='profanityphrase-detail'),
	path('profanity-phrase/create/', views.ProfanityPhraseCreateView.as_view(), name='profanityphrase-create'),
	path('profanity-phrase/<int:pk>/edit/', views.ProfanityPhraseUpdateView.as_view(), name='profanityphrase-update'),
	path('profanity-phrase/<int:pk>/delete/', views.ProfanityPhraseDeleteView.as_view(), name='profanityphrase-delete'),

	path('profanity-filter/', views.ProfanityFilterListView.as_view(), name='profanityfilter-list'),
	path('profanity-filter/<int:pk>/', views.ProfanityFilterDetailView.as_view(), name='profanityfilter-detail'),
	path('profanity-filter/create/', views.ProfanityFilterCreateView.as_view(), name='profanityfilter-create'),
	path('profanity-filter/<int:pk>/edit/', views.ProfanityFilterUpdateView.as_view(), name='profanityfilter-update'),
	path('profanity-filter/<int:pk>/delete/', views.ProfanityFilterDeleteView.as_view(), name='profanityfilter-delete'),

]
