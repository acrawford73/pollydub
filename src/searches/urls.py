from django.urls import path
from . import views

urlpatterns = [

	path('search/', views.SearchView.as_view(), name='search'),
	path('search/results/', views.SearchResultsView.as_view(), name='search-results'),
	path('search/history/', views.SearchHistoryView.as_view(), name='search-history'),
	path('search/history/clear/', views.SearchHistoryClearView.as_view(), name='search-history-clear'),

]