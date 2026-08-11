from django.urls import path
from . import views

urlpatterns = [

	path('about/', views.About.as_view(), name='about'),
	path('terms/', views.Terms.as_view(), name='terms'),
	path('privacy/', views.Privacy.as_view(), name='privacy'),
	path('help/', views.Help.as_view(), name='help'),
	path('license/', views.License.as_view(), name='license'),
	path('guidelines/', views.Guidelines.as_view(), name='guidelines'),
	path('guide/', views.Guide.as_view(), name='guide'),
	path('faq/', views.FAQ.as_view(), name='faq'),
	path('pricing/', views.Pricing.as_view(), name='pricing'),

	# Robots
	path('robots.txt', views.Robots.as_view(content_type='text/plain'), name='robots'),

	# Security
	path('.well-known/security.txt', views.Security.as_view(content_type='text/plain'), name='security'),

]