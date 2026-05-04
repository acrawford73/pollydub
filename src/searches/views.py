import re
from django.urls import reverse_lazy
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.core.paginator import Paginator
from django.shortcuts import redirect

from custom_auth.owner import OwnerListView, OwnerDeleteView, OwnerTemplateView, OwnerView

from searches.models import SearchHistory
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment
from languages.models import Language



class SearchView(OwnerTemplateView):
	template_name = 'searches/searches_search.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Search'
		# Get all languages for dropdown
		context['languages'] = Language.objects.filter(enabled=True).order_by('language_name')
		# Get default English language
		try:
			context['default_language'] = Language.objects.get(language_code='en')
		except Language.DoesNotExist:
			context['default_language'] = None
		return context


class SearchResultsView(OwnerTemplateView):
	template_name = 'searches/searches_search_results.html'

	def get(self, request, *args, **kwargs):
		if request.GET.get('from_form') == '1':
			query = request.GET.get('q', '').strip()
			language_id = request.GET.get('language', '')
			if language_id:
				try:
					selected_language = Language.objects.get(id=language_id)
				except Language.DoesNotExist:
					selected_language = None
			else:
				try:
					selected_language = Language.objects.get(language_code='en')
				except Language.DoesNotExist:
					selected_language = None
			if query and selected_language:
				SearchHistory.objects.create(
					owner=request.user,
					query=query,
					case_sensitive=request.GET.get('case_sensitive', '') == 'on',
					whole_word=request.GET.get('whole_word', '') == 'on',
					language=selected_language,
				)
			# Redirect to same URL without from_form so refresh/pagination don't re-record
			params = request.GET.copy()
			if 'from_form' in params:
				del params['from_form']
			redirect_url = request.path + ('?' + params.urlencode() if params else '')
			return redirect(redirect_url)
		return super().get(request, *args, **kwargs)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Search Results'
		
		# Get search parameters
		query = self.request.GET.get('q', '').strip()
		case_sensitive = self.request.GET.get('case_sensitive', '') == 'on'
		whole_word = self.request.GET.get('whole_word', '') == 'on'
		language_id = self.request.GET.get('language', '')
		try:
			per_page = int(self.request.GET.get('per_page', 25))
		except (ValueError, TypeError):
			per_page = 25
		
		# Validate per_page
		if per_page not in [25, 50, 75, 100]:
			per_page = 25
		
		context['query'] = query
		context['case_sensitive'] = case_sensitive
		context['whole_word'] = whole_word
		context['per_page'] = per_page
		
		# Get languages for dropdown
		context['languages'] = Language.objects.filter(enabled=True).order_by('language_name')
		
		# Get selected language
		if language_id:
			try:
				context['selected_language'] = Language.objects.get(id=language_id)
			except Language.DoesNotExist:
				context['selected_language'] = None
		else:
			# Default to English
			try:
				context['selected_language'] = Language.objects.get(language_code='en')
			except Language.DoesNotExist:
				context['selected_language'] = None
		
		results = []

		if query:
			# Build search query
			if case_sensitive:
				lookup = 'text__contains'
			else:
				lookup = 'text__icontains'
			
			# Search in TranscriptionSegments
			transcription_segments = TranscriptionSegment.objects.filter(
				transcription__owner=self.request.user
			).select_related('transcription', 'transcription__media', 'transcription__original_language')
			
			# Filter by language if specified
			if context['selected_language']:
				transcription_segments = transcription_segments.filter(
					transcription__original_language=context['selected_language']
				)
			
			# Apply text search
			if whole_word:
				# Explicit boundaries: not in middle of a word (portable across DB regex engines)
				pattern = r'(^|[^a-zA-Z0-9_])' + re.escape(query) + r'([^a-zA-Z0-9_]|$)'
				if case_sensitive:
					transcription_segments = transcription_segments.filter(text__regex=pattern)
				else:
					transcription_segments = transcription_segments.filter(text__iregex=pattern)
			else:
				# Regular contains/icontains
				transcription_segments = transcription_segments.filter(**{lookup: query})
			
			# Convert to results
			for segment in transcription_segments:
				results.append({
					'type': 'Transcription',
					'transcription': segment.transcription,
					'translation': None,
					'segment': segment,
					'media': segment.transcription.media,
					'media_type': segment.transcription.media.media_type,
					'segment_idx': segment.idx,
					'segment_text': segment.text,
				})
			
			# Search in TranslationSegments
			translation_segments = TranslationSegment.objects.filter(
				translation__owner=self.request.user
			).select_related('translation', 'translation__media', 'translation__target_language')
			
			# Filter by language if specified
			if context['selected_language']:
				translation_segments = translation_segments.filter(
					translation__target_language=context['selected_language']
				)
			
			# Apply text search
			if whole_word:
				pattern = r'(^|[^a-zA-Z0-9_])' + re.escape(query) + r'([^a-zA-Z0-9_]|$)'
				if case_sensitive:
					translation_segments = translation_segments.filter(text__regex=pattern)
				else:
					translation_segments = translation_segments.filter(text__iregex=pattern)
			else:
				translation_segments = translation_segments.filter(**{lookup: query})
			
			# Convert to results
			for segment in translation_segments:
				results.append({
					'type': 'Translation',
					'transcription': None,
					'translation': segment.translation,
					'segment': segment,
					'media': segment.translation.media,
					'media_type': segment.translation.media.media_type,
					'segment_idx': segment.idx,
					'segment_text': segment.text,
				})
			
			# Sort results by media created descending (newest first), then by segment index
			results.sort(key=lambda x: x['segment_idx'])
			results.sort(key=lambda x: x['media'].created, reverse=True)
			
			# Highlight matched text in results
			for result in results:
				result['highlighted_text'] = self._highlight_text(
					result['segment_text'],
					query,
					case_sensitive,
					whole_word
				)
		
		# Paginate results
		paginator = Paginator(results, per_page)
		page_number = self.request.GET.get('page', 1)
		page_obj = paginator.get_page(page_number)
		
		context['results'] = page_obj
		context['page_obj'] = page_obj
		
		return context
	
	def _highlight_text(self, text, query, case_sensitive, whole_word=False):
		"""Highlight the matched query text by wrapping it in <strong> tags."""
		if not query:
			return text
		escaped = re.escape(query)
		if whole_word:
			# Only highlight when query is a whole word (same boundaries as DB filter)
			pattern = r'(?<![a-zA-Z0-9_])' + escaped + r'(?![a-zA-Z0-9_])'
		else:
			pattern = escaped
		flags = 0 if case_sensitive else re.IGNORECASE
		highlighted = re.sub(
			pattern,
			lambda m: f'<strong>{m.group()}</strong>',
			text,
			flags=flags
		)
		return highlighted


class SearchHistoryView(OwnerListView):
	""" Show user's recent search history. """
	template_name = 'searches/searches_search_history.html'
	model = SearchHistory
	context_object_name = 'search_history'
	ordering = ['-created_at']
	paginate_by = 20

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Search History'
		return context


class SearchHistoryDeleteView(OwnerDeleteView):
	"""Delete a search history item for the current user."""
	model = SearchHistory
	context_object_name = 'search_history'
	success_url = reverse_lazy('search-history')

	def get(self, request, *args, **kwargs):
		return redirect('search-history')

	def post(self, request, *args, **kwargs):
		SearchHistory.objects.filter(owner=request.user).delete()
		return redirect('search-history')


class SearchHistoryClearView(OwnerView):
	"""Clear search history for the current user."""

	def get(self, request, *args, **kwargs):
		return redirect('search-history')

	def post(self, request, *args, **kwargs):
		SearchHistory.objects.filter(owner=request.user).delete()
		return redirect('search')
