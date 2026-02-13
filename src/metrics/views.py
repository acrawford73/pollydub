from django.shortcuts import render
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from django.utils import timezone
from django.conf import settings

from custom_auth.owner import OwnerListView

from .models import Metric


class MetricsListView(OwnerListView):
	model = Metric
	template_name = 'metrics/metrics_list.html'
	context_object_name = 'metrics'
	ordering = ['-created_at']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('metric_app', 'metric_type', 'owner')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Metrics'
		return context
