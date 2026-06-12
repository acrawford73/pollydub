import logging

from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.http import JsonResponse
from django.contrib import messages

from custom_auth.owner import OwnerCreateView, OwnerDeleteView, OwnerFormView

from .models import Summary

from celery import chain
from .tasks import ollama_summary_task

from .forms import OllamaSummarySelectLanguageForm

logger = logging.getLogger('dubs')


class OllamaSummaryCreateView(OwnerCreateView):
	"""
	Create a summary for a media using Ollama.
	POST /summary/create/
	"""
	model = Summary
	template_name = 'ollama/summary_create.html'
	context_object_name = 'summary'
	ordering = ['-created_at']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('owner', 'media', 'language')
		return qs

	def form_valid(self, form):
		summary = form.save(commit=False)
		summary.owner = self.request.user
		summary.save()
		return super().form_valid(form)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Generate Summary'
		context['form'] = OllamaSummarySelectLanguageForm(owner=self.request.user)
		context['media'] = self.media
		return context
