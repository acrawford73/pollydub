from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render, get_object_or_404
from django.views.generic import TemplateView

from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator


CACHE_TTL = 60 * 60


class Terms(TemplateView):
	template_name = 'core/terms.html'
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Terms'
		context['page_description'] = 'Terms of service for using PollyDub.'
		return context


class Privacy(TemplateView):
	template_name = 'core/privacy.html'
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Privacy'
		context['page_description'] = 'Privacy policy for PollyDub users and visitors.'
		return context


class License(TemplateView):
	template_name = 'core/license.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'License'
		context['page_description'] = 'Software license information for PollyDub.'
		return context


class Help(LoginRequiredMixin, TemplateView):
	template_name = 'core/help.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Help'
		context['page_description'] = 'Help and documentation for using PollyDub.'
		return context


class Guidelines(TemplateView):
	template_name = 'core/guidelines.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Guidelines'
		context['page_description'] = 'Community and usage guidelines for PollyDub.'
		return context


class FAQ(TemplateView):
	template_name = 'core/faq.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'FAQ'
		context['page_description'] = 'Frequently asked questions about PollyDub transcription, translation, and subtitles.'
		return context


class Pricing(TemplateView):
	template_name = 'core/pricing.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Pricing'
		context['page_description'] = 'PollyDub pricing plans for transcription, translation, and subtitle video creation.'
		return context


@method_decorator(cache_page(CACHE_TTL), name='dispatch')
class Robots(TemplateView):
	template_name = 'robots.txt'


@method_decorator(cache_page(CACHE_TTL), name='dispatch')
class Security(TemplateView):
	template_name = 'security.txt'
