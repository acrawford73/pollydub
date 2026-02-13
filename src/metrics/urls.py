import uuid
from django.urls import path
from . import views


urlpatterns = [

	path('metrics/', views.MetricsListView.as_view(), name='metrics-list'),

]