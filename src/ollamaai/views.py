import logging

from django.shortcuts import redirect, get_object_or_404

from files.models import Media
from transcriptions.models import Transcription
from django.urls import reverse, reverse_lazy
from django.http import JsonResponse
from django.contrib import messages
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin

from custom_auth.owner import OwnerDetailView, OwnerDeleteView

from .models import Summary

logger = logging.getLogger('ollamai')


class OllamaSummaryCreateView(LoginRequiredMixin, View):
	"""
	Queue Ollama summary generation for a media item (English via transcription language).
	POST /summary/<uuid:pk>/generate/
	"""
	def post(self, request, pk):
		media = get_object_or_404(Media, pk=pk, owner=request.user)
		transcription = media.captions.filter(status=Transcription.Status.COMPLETE).first()
		if not transcription:
			messages.warning(request, "Transcription must be complete before generating a summary.")
			return redirect('media-detail', pk=media.pk)

		# Check if summary status is already pending/queued/summarizing, if so then skip the generation
		summary_record = Summary.objects.filter(
			transcription_id=transcription.id,
			owner_id=request.user.id,
			status__in=[Summary.Status.PENDING, Summary.Status.QUEUED, Summary.Status.SUMMARIZING]).first()
		if summary_record:
			messages.warning(request, "Summary generation is already in progress. Please check back in a few minutes.")
			return redirect('media-detail', pk=media.pk)

		Summary.objects.create(
			owner=request.user,
			transcription=transcription,
			summary_text='Pending',
			status=Summary.Status.QUEUED,
		)
		from .tasks import ollama_summary_task
		
		ollama_summary_task.delay(media.id, request.user.id, transcription.id)

		messages.success(request, "Summary generation has been queued. Please check back in a few minutes.")
		logger.debug(f"OllamaSummaryCreateView, summary task queued: media={media.id}, transcription={transcription.id}, user={request.user.id}")
		return redirect('media-detail', pk=media.pk)


# class OllamaSummaryDetailView(OwnerDetailView):
# 	"""
# 	Detail a summary for a media using Ollama.
# 	GET /summary/<int:pk>/
# 	"""
# 	model = Summary
# 	template_name = 'ollama/summary_detail.html'
# 	context_object_name = 'summary'
# 	ordering = ['-created_at']

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related('owner', 'transcription', 'language')
# 		return qs
	
# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Summary Detail'
# 		return context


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


# class OllamaSummaryDeleteView(OwnerDeleteView):
# 	"""
# 	Delete a summary for a media using Ollama.
# 	GET /summary/<int:pk>/delete/
# 	"""
# 	model = Summary
# 	template_name = 'ollama/summary_delete.html'
# 	context_object_name = 'summary'
# 	success_url = reverse_lazy('ollama-summary-list')

# 	def get_queryset(self):
# 		qs = super().get_queryset()
# 		qs = qs.select_related('owner', 'transcription', 'language')
# 		return qs
	
# 	def get_context_data(self, **kwargs):
# 		context = super().get_context_data(**kwargs)
# 		context['page_title'] = 'Summary Delete'
# 		return context
