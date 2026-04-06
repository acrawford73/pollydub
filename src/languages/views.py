from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView

from .models import Language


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
