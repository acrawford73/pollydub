from django.urls import path
from . import views


urlpatterns = [

	path('languages/', views.LanguageListView.as_view(), name='language-list'),

]