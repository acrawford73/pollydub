from django.urls import path
from . import views


urlpatterns = [

	path('summary/<uuid:pk>/generate/', views.OllamaSummaryCreateView.as_view(), name='ollama-summary-create'),
	# path('summary/<int:pk>/', views.OllamaSummaryDetailView.as_view(), name='ollama-summary-detail'),
	path('summary/<int:pk>/status/', views.OllamaSummaryStatusView.as_view(), name='ollama-summary-status'),
	# path('summary/<int:pk>/delete/', views.OllamaSummaryDeleteView.as_view(), name='ollama-summary-delete'),

]
