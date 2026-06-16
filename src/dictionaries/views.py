import logging

from django.shortcuts import render, redirect, get_object_or_404
# from django.views import View
from django.views.generic import CreateView, ListView, DetailView, UpdateView, DeleteView, FormView
from django.http import HttpResponse
from django.contrib import messages
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin

from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView
from custom_auth.owner import OwnerTemplateView, OwnerFormView

from .models import Dictionary, DictionaryUser, NoBreakAfter, Interjection, Conjunction, ProfanityPhrase, ProfanityFilter
from languages.models import Language

logger = logging.getLogger('dictionaries')


def initial_language_english():
	pk = Language.objects.filter(language_code='en').values_list('pk', flat=True).first()
	return {'language': pk} if pk is not None else {}


# Platform Dictionary

class DictionaryListView(LoginRequiredMixin, ListView):
	model = Dictionary
	template = 'dictionaries/dictionary_list.html'
	context_object_name = 'assets'
	ordering = ['language__language_code', 'phrase']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Dictionary List'
		return context


class DictionaryDetailView(LoginRequiredMixin, DetailView):
	model = Dictionary
	template = 'dictionaries/dictionary_detail.html'
	context_object_name = 'asset'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Dictionary Phrase'
		return context


class DictionaryCreateView(LoginRequiredMixin, CreateView):
	model = Dictionary
	template_name = 'dictionaries/dictionary_form.html'
	fields = ['phrase', 'replacement', 'language']

	def get_initial(self):
		initial = super().get_initial()
		initial.update(initial_language_english())
		return initial
	
	def get_success_url(self):
		return reverse_lazy('dictionary-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Create Dictionary Phrase'
		return context


class DictionaryUpdateView(LoginRequiredMixin, UpdateView):
	model = Dictionary
	template_name = 'dictionaries/dictionary_form.html'
	context_object_name = 'asset'
	fields = ['phrase', 'replacement', 'language']
	
	def get_success_url(self):
		return reverse_lazy('dictionary-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Update Dictionary Phrase'
		return context


class DictionaryDeleteView(LoginRequiredMixin, DeleteView):
	model = Dictionary
	template_name = 'dictionaries/dictionary_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('dictionary-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Delete Dictionary Phrase'
		return context


# User Dictionary

class DictionaryUserListView(OwnerListView):
	model = DictionaryUser
	template = 'dictionaries/dictionaryuser_list.html'
	context_object_name = 'assets'
	ordering = ['phrase']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Dictionary List'
		return context


class DictionaryUserDetailView(OwnerDetailView):
	model = DictionaryUser
	template = 'dictionaries/dictionaryuser_detail.html'
	context_object_name = 'asset'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Dictionary Phrase'
		return context


class DictionaryUserCreateView(OwnerCreateView):
	model = DictionaryUser
	template_name = 'dictionaries/dictionaryuser_form.html'
	fields = ['phrase', 'replacement', 'language']

	def get_initial(self):
		initial = super().get_initial()
		initial.update(initial_language_english())
		return initial
	
	def get_success_url(self):
		return reverse_lazy('dictionary-user-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Create Dictionary Phrase'
		return context


class DictionaryUserUpdateView(OwnerUpdateView):
	model = DictionaryUser
	template_name = 'dictionaries/dictionaryuser_form.html'
	context_object_name = 'asset'
	fields = ['phrase', 'replacement', 'language']
	
	def get_success_url(self):
		return reverse_lazy('dictionary-user-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Update Dictionary Phrase'
		return context


class DictionaryUserDeleteView(OwnerDeleteView):
	model = DictionaryUser
	template_name = 'dictionaries/dictionaryuser_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('dictionary-user-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Delete Dictionary Phrase'
		return context


# Conjunctions

class ConjunctionListView(LoginRequiredMixin, ListView):
	model = Conjunction
	template = 'dictionaries/conjunction_list.html'
	context_object_name = 'assets'
	ordering = ['item']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Conjunction List'
		return context


class ConjunctionDetailView(LoginRequiredMixin, DetailView):
	model = Conjunction
	template = 'dictionaries/conjunction_detail.html'
	context_object_name = 'asset'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Conjunction'
		return context


class ConjunctionCreateView(LoginRequiredMixin, CreateView):
	model = Conjunction
	template = 'dictionaries/conjunction_form.html'
	fields = ['item', 'language']

	def get_initial(self):
		initial = super().get_initial()
		initial.update(initial_language_english())
		return initial
	
	def get_success_url(self):
		return reverse_lazy('conjunction-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Create Conjunction'
		return context


class ConjunctionUpdateView(LoginRequiredMixin, UpdateView):
	model = Conjunction
	template = 'dictionaries/conjunction_form.html'
	context_object_name = 'asset'
	fields = ['item', 'language']
	
	def get_success_url(self):
		return reverse_lazy('conjunction-list')
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Update Conjunction'
		return context

class ConjunctionDeleteView(LoginRequiredMixin, DeleteView):
	model = Conjunction
	template = 'dictionaries/conjunction_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('conjunction-list')
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Delete Conjunction'
		return context


# No Break After

class NoBreakAfterListView(LoginRequiredMixin, ListView):
	model = NoBreakAfter
	template = 'dictionaries/nobreakafter_list.html'
	context_object_name = 'assets'
	ordering = ['item']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'No Break After List'
		return context


class NoBreakAfterDetailView(LoginRequiredMixin, DetailView):
	model = NoBreakAfter
	template = 'dictionaries/nobreakafter_detail.html'
	context_object_name = 'asset'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'No Break After'
		return context


class NoBreakAfterCreateView(LoginRequiredMixin, CreateView):
	model = NoBreakAfter
	template = 'dictionaries/nobreakafter_form.html'
	fields = ['item', 'language']

	def get_initial(self):
		initial = super().get_initial()
		initial.update(initial_language_english())
		return initial
	
	def get_success_url(self):
		return reverse_lazy('nobreakafter-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Create No Break After'
		return context


class NoBreakAfterUpdateView(LoginRequiredMixin, UpdateView):
	model = NoBreakAfter
	template = 'dictionaries/nobreakafter_form.html'
	context_object_name = 'asset'
	fields = ['item', 'language']
	
	def get_success_url(self):
		return reverse_lazy('nobreakafter-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Update No Break After'
		return context


class NoBreakAfterDeleteView(LoginRequiredMixin, DeleteView):
	model = NoBreakAfter
	template = 'dictionaries/nobreakafter_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('nobreakafter-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Delete No Break After'
		return context


# Interjections

class InterjectionListView(LoginRequiredMixin, ListView):
	model = Interjection
	template = 'dictionaries/interjection_list.html'
	context_object_name = 'assets'
	ordering = ['item']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Interjection List'
		return context


class InterjectionDetailView(LoginRequiredMixin, DetailView):
	model = Interjection
	template = 'dictionaries/interjection_detail.html'
	context_object_name = 'asset'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Interjection'
		return context


class InterjectionCreateView(LoginRequiredMixin, CreateView):
	model = Interjection
	template = 'dictionaries/interjection_form.html'
	fields = ['item', 'language']

	def get_initial(self):
		initial = super().get_initial()
		initial.update(initial_language_english())
		return initial
	
	def get_success_url(self):
		return reverse_lazy('interjection-list')
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Create Interjection'
		return context


class InterjectionUpdateView(LoginRequiredMixin, UpdateView):
	model = Interjection
	template = 'dictionaries/interjection_form.html'
	context_object_name = 'asset'
	fields = ['item', 'language']
	
	def get_success_url(self):
		return reverse_lazy('interjection-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Update Interjection'
		return context


class InterjectionDeleteView(LoginRequiredMixin, DeleteView):
	model = Interjection
	template = 'dictionaries/interjection_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('interjection-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Delete Interjection'
		return context


# Profanity Phrases

class ProfanityPhraseListView(LoginRequiredMixin, ListView):
	model = ProfanityPhrase
	template_name = 'dictionaries/profanityphrase_list.html'
	context_object_name = 'assets'
	ordering = ['language__language_name', 'phrase']

	def get_selected_language(self):
		language_id = self.request.GET.get('language')
		if language_id:
			try:
				return Language.objects.filter(pk=language_id, enabled=True).first()
			except (Language.DoesNotExist, ValueError, TypeError):
				pass
		try:
			return Language.objects.get(language_code='en')
		except Language.DoesNotExist:
			return None

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		selected_language = self.get_selected_language()
		if selected_language:
			qs = qs.filter(language=selected_language)
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Profanity Phrase List'
		selected_language = self.get_selected_language()
		context['selected_language'] = selected_language
		try:
			default_language = Language.objects.get(language_code='en')
		except Language.DoesNotExist:
			default_language = None
		context['default_language'] = default_language
		language_ids = set(
			ProfanityPhrase.objects.exclude(language__isnull=True).values_list('language_id', flat=True).distinct()
		)
		if default_language:
			language_ids.add(default_language.pk)
		context['languages'] = Language.objects.filter(pk__in=language_ids).order_by('language_name')
		return context


class ProfanityPhraseDetailView(LoginRequiredMixin, DetailView):
	model = ProfanityPhrase
	template_name = 'dictionaries/profanityphrase_detail.html'
	context_object_name = 'asset'

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('language')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Profanity Phrase'
		return context


class ProfanityPhraseCreateView(LoginRequiredMixin, CreateView):
	model = ProfanityPhrase
	template_name = 'dictionaries/profanityphrase_form.html'
	fields = ['phrase', 'language']
	
	def get_initial(self):
		initial = super().get_initial()
		initial.update(initial_language_english())
		return initial
	
	def get_success_url(self):
		return reverse_lazy('profanityphrase-list')
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Create Profanity Phrase'
		return context


class ProfanityPhraseUpdateView(LoginRequiredMixin, UpdateView):
	model = ProfanityPhrase
	template_name = 'dictionaries/profanityphrase_form.html'
	context_object_name = 'asset'
	fields = ['phrase', 'language']
	
	def get_success_url(self):
		return reverse_lazy('profanityphrase-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Update Profanity Phrase'
		return context


class ProfanityPhraseDeleteView(LoginRequiredMixin, DeleteView):
	model = ProfanityPhrase
	template_name = 'dictionaries/profanityphrase_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('profanityphrase-list')
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Delete Profanity Phrase'
		return context


# Profanity Filters

class ProfanityFilterListView(LoginRequiredMixin, ListView):
	model = ProfanityFilter
	template_name = 'dictionaries/profanityfilter_list.html'
	context_object_name = 'assets'
	ordering = ['filter_type']

	def get_queryset(self):
		qs = super().get_queryset()
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Profanity Filter List'
		return context


class ProfanityFilterDetailView(LoginRequiredMixin, DetailView):
	model = ProfanityFilter
	template_name = 'dictionaries/profanityfilter_detail.html'
	context_object_name = 'asset'

	def get_queryset(self):
		qs = super().get_queryset()
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Profanity Filter'
		return context


class ProfanityFilterCreateView(LoginRequiredMixin, CreateView):
	model = ProfanityFilter
	template_name = 'dictionaries/profanityfilter_form.html'
	fields = ['filter_type', 'description']

	def get_success_url(self):
		return reverse_lazy('profanityfilter-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Create Profanity Filter'
		return context


class ProfanityFilterUpdateView(LoginRequiredMixin, UpdateView):
	model = ProfanityFilter
	template_name = 'dictionaries/profanityfilter_form.html'
	context_object_name = 'asset'
	fields = ['filter_type', 'description']
	
	def get_success_url(self):
		return reverse_lazy('profanityfilter-list')
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Update Profanity Filter'
		return context


class ProfanityFilterDeleteView(LoginRequiredMixin, DeleteView):
	model = ProfanityFilter
	template_name = 'dictionaries/profanityfilter_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('profanityfilter-list')
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Delete Profanity Filter'
		return context
