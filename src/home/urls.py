from django.urls import path
from . import views


urlpatterns = [

	path('', views.Home.as_view(), name='home'),
	path('pricing/', views.Pricing.as_view(), name='pricing'),

]
