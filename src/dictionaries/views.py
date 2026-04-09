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

from .models import Dictionary, DictionaryUser
from languages.models import Language

logger = logging.getLogger('dictionaries')


def _initial_language_english():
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
		initial.update(_initial_language_english())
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
		initial.update(_initial_language_english())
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
