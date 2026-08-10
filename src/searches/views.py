import re
from django.urls import reverse_lazy
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.core.paginator import Paginator
from django.shortcuts import redirect
from django.db.models import F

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
		paginator = Paginator([], per_page, orphans=0)
		try:
			page_number = int(self.request.GET.get('page', 1))
		except (ValueError, TypeError):
			page_number = 1
		page_obj = paginator.get_page(page_number)

		if query:
			if whole_word:
				pattern = r'(^|[^a-zA-Z0-9_])' + re.escape(query) + r'([^a-zA-Z0-9_]|$)'
				if case_sensitive:
					text_filters = {'text__regex': pattern}
				else:
					text_filters = {'text__iregex': pattern}
			elif case_sensitive:
				text_filters = {'text__contains': query}
			else:
				text_filters = {'text__icontains': query}

			selected_language = context['selected_language']

			transcriptions = Transcription.objects.filter(owner=self.request.user)
			if selected_language:
				transcriptions = transcriptions.filter(original_language=selected_language)

			transcription_hits = list(
				TranscriptionSegment.objects.filter(
					transcription_id__in=transcriptions.values('id'),
					**text_filters,
				).annotate(
					media_created_at=F('transcription__media__created_at'),
				).values('pk', 'media_created_at', 'idx')
			)

			translations = Translation.objects.filter(owner=self.request.user)
			if selected_language:
				translations = translations.filter(target_language=selected_language)

			translation_hits = list(
				TranslationSegment.objects.filter(
					translation_id__in=translations.values('id'),
					**text_filters,
				).annotate(
					media_created_at=F('translation__media__created_at'),
				).values('pk', 'media_created_at', 'idx')
			)

			hit_rows = [
				{'pk': hit['pk'], 'media_created_at': hit['media_created_at'], 'idx': hit['idx'], 'result_type': 'Transcription'}
				for hit in transcription_hits
			] + [
				{'pk': hit['pk'], 'media_created_at': hit['media_created_at'], 'idx': hit['idx'], 'result_type': 'Translation'}
				for hit in translation_hits
			]
			hit_rows.sort(key=lambda row: row['idx'])
			hit_rows.sort(key=lambda row: row['media_created_at'], reverse=True)

			paginator = Paginator(hit_rows, per_page, orphans=0)
			page_obj = paginator.get_page(page_number)
			page_hit_rows = page_obj.object_list

			transcription_pks = [row['pk'] for row in page_hit_rows if row['result_type'] == 'Transcription']
			translation_pks = [row['pk'] for row in page_hit_rows if row['result_type'] == 'Translation']

			transcription_segments = {
				segment.pk: segment
				for segment in TranscriptionSegment.objects.filter(
					pk__in=transcription_pks
				).select_related('transcription', 'transcription__media', 'transcription__original_language')
			}
			translation_segments = {
				segment.pk: segment
				for segment in TranslationSegment.objects.filter(
					pk__in=translation_pks
				).select_related('translation', 'translation__media', 'translation__target_language')
			}

			for row in page_hit_rows:
				if row['result_type'] == 'Transcription':
					segment = transcription_segments[row['pk']]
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
				else:
					segment = translation_segments[row['pk']]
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
				results[-1]['highlighted_text'] = self._highlight_text(
					results[-1]['segment_text'],
					query,
					case_sensitive,
					whole_word
				)

		context['results'] = results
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
	success_url = reverse_lazy('search-history')

	def get(self, request, *args, **kwargs):
		"""No confirmation page; ignore GET (e.g. bookmarked URL)."""
		return redirect(self.success_url)


class SearchHistoryClearView(OwnerView):
	"""Clear search history for the current user."""

	def get(self, request, *args, **kwargs):
		return redirect('search-history')

	def post(self, request, *args, **kwargs):
		SearchHistory.objects.filter(owner=request.user).delete()
		return redirect('search')
