import logging

from django.shortcuts import render, redirect, get_object_or_404
# from django.views import View
from django.views.generic import CreateView, ListView, DetailView, UpdateView, DeleteView, FormView
from django.http import HttpResponse
from django.contrib import messages
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin

# from custom_auth.owner import OwnerListView, OwnerDetailView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView
# from custom_auth.owner import OwnerTemplateView, OwnerFormView

from .models import Dictionary
from languages.models import Language

logger = logging.getLogger(__name__)


# Dictionary items are not separated from users
# Anyone can see all dictionary items

class DictionaryListView(LoginRequiredMixin, ListView):
	model = Dictionary
	template = 'dictionaries/dictionary_list.html'
	context_object_name = 'assets'
	ordering = ['phrase']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('owner', 'language')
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
		qs = qs.select_related('owner', 'language')
		return qs
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Dictionary Detail'
		return context


class DictionaryUpdateView(LoginRequiredMixin, UpdateView):
	model = Dictionary
	template_name = 'dictionaries/dictionary_form.html'
	context_object_name = 'asset'
	
	def get_success_url(self):
		return reverse_lazy('dictionary-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Dictionary Update'
		return context


class DictionaryDeleteView(LoginRequiredMixin, DeleteView):
	model = Dictionary
	template_name = 'dictionaries/dictionary_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('dictionary-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Dictionary Delete'
		return context
