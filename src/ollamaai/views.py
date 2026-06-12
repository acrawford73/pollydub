import logging

from django.shortcuts import redirect, get_object_or_404

from files.models import Media
from transcriptions.models import Transcription
from django.urls import reverse, reverse_lazy
from django.http import JsonResponse
from django.contrib import messages
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin

from custom_auth.owner import OwnerCreateView, OwnerDetailView, OwnerDeleteView, OwnerFormView

from .models import Summary

from celery import chain
from .tasks import ollama_summary_task

from .forms import OllamaSummarySelectLanguageForm

logger = logging.getLogger('ollamai')


class OllamaSummaryCreateView(OwnerCreateView):
	"""
	Create a summary for a media using Ollama.
	GET/POST /summary/<uuid:pk>/generate/
	"""
	model = Summary
	form_class = OllamaSummarySelectLanguageForm
	template_name = 'ollama/summary_create.html'
	context_object_name = 'summary'
	ordering = ['-created_at']

	def dispatch(self, request, *args, **kwargs):
		self.media = get_object_or_404(Media, pk=kwargs['pk'], owner=request.user)
		return super().dispatch(request, *args, **kwargs)

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('owner', 'transcription', 'language')
		return qs

	def form_valid(self, form):
		transcription = self.media.captions.filter(status=Transcription.Status.COMPLETE).first()
		if not transcription:
			messages.error(self.request, "Transcription must be complete before generating a summary.")
			return redirect('media-detail', pk=self.media.pk)

		summary = form.save(commit=False)
		summary.owner = self.request.user
		summary.transcription = transcription
		summary.summary_text = 'Pending'
		summary.status = Summary.Status.QUEUED
		summary.save()

		ollama_summary_task.delay(self.media.id, self.request.user.id, transcription.id)
		messages.success(self.request, "Summary task queued. Please check back later.")
		logger.debug(f"OllamaSummaryCreateView, summary task queued: media={self.media.id}, transcription={transcription.id}, user={self.request.user.id}")
		return redirect('media-detail', pk=self.media.pk)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Generate Summary'
		context['media'] = self.media
		return context


class OllamaSummaryDetailView(OwnerDetailView):
	"""
	Detail a summary for a media using Ollama.
	GET /summary/<int:pk>/
	"""
	model = Summary
	template_name = 'ollama/summary_detail.html'
	context_object_name = 'summary'
	ordering = ['-created_at']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('owner', 'transcription', 'language')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Summary Detail'
		return context


class OllamaSummaryStatusView(LoginRequiredMixin, View):
	"""
	Status of summary task for a media using Ollama.
	GET /summary/<int:pk>/status/
	"""
	model = Summary
	template_name = 'ollama/summary_status.html'
	context_object_name = 'summary'
	ordering = ['-created_at']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('owner', 'transcription', 'language')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Summary Status'
		return context


class OllamaSummaryDeleteView(OwnerDeleteView):
	"""
	Delete a summary for a media using Ollama.
	GET /summary/<int:pk>/delete/
	"""
	model = Summary
	template_name = 'ollama/summary_delete.html'
	context_object_name = 'summary'
	success_url = reverse_lazy('ollama-summary-list')

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('owner', 'transcription', 'language')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Summary Delete'
		return context
