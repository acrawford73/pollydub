from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView

from custom_auth.owner import OwnerListView, OwnerCreateView, OwnerUpdateView, OwnerDeleteView

from .models import Language, LanguageFontUser, Font

from .forms import LanguageFontUserForm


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

	def get_queryset(self):
		return super().get_queryset().filter(enabled=True)

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Installed Subtitle Fonts'
		return context


class LanguageFontUserListView(OwnerListView):
	model = LanguageFontUser
	template_name = 'languages/languagefontuser_list.html'
	context_object_name = 'assets'
	ordering = ['language__language_name']

	def get_queryset(self):
		qs = super().get_queryset()
		return qs.select_related('language', 'font', 'font__font_style', 'font_style')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Subtitle Fonts'
		return context


class LanguageFontUserCreateView(OwnerCreateView):
	model = LanguageFontUser
	form_class = LanguageFontUserForm
	template_name = 'languages/languagefontuser_form.html'

	def get_queryset(self):
		qs = super().get_queryset()
		return qs.select_related('language', 'font', 'font_style')

	def get_initial(self):
		initial = super().get_initial()
		initial.update(initial_language_english())
		return initial

	def get_form_kwargs(self):
		kwargs = super().get_form_kwargs()
		kwargs['owner'] = self.request.user
		return kwargs

	def get_success_url(self):
		return reverse_lazy('language-font-user-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Add Subtitle Font'
		return context


class LanguageFontUserUpdateView(OwnerUpdateView):
	model = LanguageFontUser
	form_class = LanguageFontUserForm
	template_name = 'languages/languagefontuser_form.html'
	context_object_name = 'asset'

	def get_queryset(self):
		qs = super().get_queryset()
		return qs.select_related('language', 'font', 'font_style')

	def get_form_kwargs(self):
		kwargs = super().get_form_kwargs()
		kwargs['owner'] = self.request.user
		return kwargs

	def get_success_url(self):
		return reverse_lazy('language-font-user-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Edit Subtitle Font'
		return context


class LanguageFontUserDeleteView(OwnerDeleteView):
	model = LanguageFontUser
	template_name = 'languages/languagefontuser_delete.html'
	context_object_name = 'asset'

	def get_success_url(self):
		return reverse_lazy('language-font-user-list')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Delete Subtitle Font'
		return context
