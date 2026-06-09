from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView

from custom_auth.owner import OwnerListView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView

from .models import Language, UserLanguageFont, Font

from .forms import UserLanguageFontForm


def initial_language_english():
	pk = Language.objects.filter(language_code='en').values_list('pk', flat=True).first()
	return {'language': pk} if pk is not None else {}


class LanguageListView(LoginRequiredMixin, ListView):
	model = Language
	template_name = 'languages/language_list.html'
	context_object_name = 'assets'
	ordering = ['language_name']

	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.select_related('font').filter(enabled=True)
		return qs

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Languages'
		return context


class FontListView(LoginRequiredMixin, ListView):
	model = Font
	template_name = 'languages/font_list.html'
	context_object_name = 'assets'
	ordering = ['font_name']

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Installed Subtitle Fonts'
		return context


class UserLanguageFontListView(OwnerListView):
	model = UserLanguageFont
	template_name = 'languages/userlanguagefont_list.html'
	context_object_name = 'assets'
	ordering = ['language__language_name']

	def get_queryset(self):
		qs = super().get_queryset()
		return qs.select_related('language', 'font')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Subtitle Fonts'
		return context


class UserLanguageFontCreateView(OwnerCreateView):
	model = UserLanguageFont
	form_class = UserLanguageFontForm
	template_name = 'languages/userlanguagefont_form.html'

	def get_initial(self):
		initial = super().get_initial()
		initial.update(initial_language_english())
		return initial

	def get_success_url(self):
		return reverse_lazy('user-language-font-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Add Subtitle Font'
		return context


class UserLanguageFontUpdateView(OwnerUpdateView):
	model = UserLanguageFont
	form_class = UserLanguageFontForm
	template_name = 'languages/userlanguagefont_form.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('user-language-font-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Edit Subtitle Font'
		return context


class UserLanguageFontDeleteView(OwnerDeleteView):
	model = UserLanguageFont
	template_name = 'languages/userlanguagefont_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('user-language-font-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Delete Subtitle Font'
		return context
