from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import render, get_object_or_404
from django.views.generic import TemplateView

from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator


CACHE_TTL = 60 * 60


class About(TemplateView):
	template_name = 'core/about.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'About'
		context['page_description'] = 'About the Pollydub project.'
		return context


class Terms(TemplateView):
	template_name = 'core/terms.html'
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Terms'
		context['page_description'] = 'Terms of service information.'
		return context


class Privacy(TemplateView):
	template_name = 'core/privacy.html'
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Privacy'
		context['page_description'] = 'Privacy policy for users and visitors.'
		return context


class License(TemplateView):
	template_name = 'core/license.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'License'
		context['page_description'] = 'Software license information.'
		return context


class Help(LoginRequiredMixin, TemplateView):
	template_name = 'core/help.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Help'
		context['page_description'] = 'Help and documentation.'
		return context


class Guidelines(LoginRequiredMixin, TemplateView):
	template_name = 'core/guidelines.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Guidelines'
		context['page_description'] = 'Community and usage guidelines.'
		return context


class Guide(LoginRequiredMixin, TemplateView):
	template_name = 'core/guide.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Guide'
		context['page_description'] = 'Guide for using the transcription, translation, dubbing, video encoding, and subtitles.'
		return context


class FAQ(TemplateView):
	template_name = 'core/faq.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'FAQ'
		context['page_description'] = 'Frequently asked questions about transcription, translation, dubbing, video encoding, and subtitles.'
		return context


class Pricing(TemplateView):
	template_name = 'core/pricing.html'

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Pricing'
		context['page_description'] = 'Pricing plans for transcription, translation, dubbing, and subtitle video creation.'
		return context


@method_decorator(cache_page(CACHE_TTL), name='dispatch')
class Robots(TemplateView):
	template_name = 'robots.txt'


@method_decorator(cache_page(CACHE_TTL), name='dispatch')
class Security(TemplateView):
	template_name = 'security.txt'
