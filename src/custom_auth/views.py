import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import render, redirect
from django.contrib.auth.hashers import make_password
from django.utils import timezone

from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth import get_user_model
from django.urls import reverse, reverse_lazy

from django.views.generic.edit import FormView
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView

from django_registration.backends.one_step.views import RegistrationView
from django.contrib.auth import login

from files.models import Media
from transcriptions.models import Transcription
from translations.models import Translation
from dubs.models import Dub
from encodes.models import Encode

from custom_auth.models import UserProfile
from dictionaries.utils import get_default_profanity_filter

from .forms import CustomAuthenticationForm, UserProfileSettingsForm

User = get_user_model()


class CustomPasswordResetView(FormView):
	template_name = 'registration/password_reset_form.html'
	form_class = PasswordResetForm

	def post(self, request, *args, **kwargs):
		form = self.get_form()
		if form.is_valid():
			email = form.cleaned_data['email']
			user = User.objects.filter(email=email).first()
			if user:
				uid = urlsafe_base64_encode(force_bytes(user.pk))
				token = default_token_generator.make_token(user)
				reset_link = request.build_absolute_uri(
					reverse('password_reset_confirm', kwargs={'uidb64': uid, 'token': token})
				)
				return render(request, 'registration/password_reset_link.html', {'reset_link': reset_link})
			else:
				return render(request, 'registration/password_reset_error.html')
		return render(request, 'registration/password_reset_complete.html')  # If email not found, let them think it worked
	
	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Password Reset'
		return context


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
	template_name = 'registration/password_reset_confirm.html'
	success_url = reverse_lazy('password_reset_complete')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Password Reset Confirm'
		return context


class CustomPasswordResetDoneView(PasswordResetDoneView):
	"""
	This view is never actually used in this case, but we override it to prevent redirection.
	"""
	def get(self, request, *args, **kwargs):
		return render(request, 'registration/password_reset_link.html')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Password Reset Link'
		return context


class CustomRegistrationView(RegistrationView):
	def register(self, form):
		user = form.save()
		# Prevent auto-login
		return user

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Register'
		return context


class CustomLoginView(LoginView):
	authentication_form = CustomAuthenticationForm

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['page_title'] = 'Login'
		return context


@login_required
def profile(request):
	media_counts = Media.objects.filter(owner=request.user).aggregate(
			video_count=Count('id', filter=Q(media_type=Media.MediaType.VIDEO)),
			audio_count=Count('id', filter=Q(media_type=Media.MediaType.AUDIO)),
		)

	stats = {
		**media_counts,
		'transcription_count': Transcription.objects.filter(owner=request.user).count(),
		'translation_count': Translation.objects.filter(owner=request.user).count(),
		'dub_count': Dub.objects.filter(owner=request.user).count(),
		'encode_count': Encode.objects.filter(owner=request.user).count(),
	}

	profile_obj = UserProfile.objects.filter(user=request.user).select_related('profanity_filter').first()
	settings_initial = {}
	if profile_obj and profile_obj.profanity_filter_id:
		settings_initial['profanity_filter'] = profile_obj.profanity_filter_id

	if request.method == 'POST' and request.POST.get('form_type') == 'settings':
		settings_form = UserProfileSettingsForm(request.POST)
		if settings_form.is_valid():
			profile_obj, _ = UserProfile.objects.get_or_create(user=request.user, defaults={'bio': ''})
			profile_obj.profanity_filter = settings_form.cleaned_data['profanity_filter']
			profile_obj.save(update_fields=['profanity_filter'])
			return redirect('profile')
	else:
		settings_form = UserProfileSettingsForm(initial=settings_initial)

	return render(request, 'custom_auth/profile.html', {
		'page_title': 'Profile',
		'settings_form': settings_form,
		'profile_obj': profile_obj,
		'default_profanity_filter': get_default_profanity_filter(),
		**stats,
	})


@login_required
def api_access_request(request):
	if request.method != 'POST':
		return redirect('profile')
	raw_key = secrets.token_urlsafe(32)
	user = request.user
	now = timezone.now()
	user.api_key = make_password(raw_key)
	user.api_key_created_at = now
	user.api_key_expires_at = now + timedelta(days=settings.API_KEY_EXPIRY_DAYS)
	user.save(update_fields=['api_key', 'api_key_created_at', 'api_key_expires_at'])
	request.session['api_key_once'] = raw_key
	return redirect('api_access_done')


@login_required
def api_access_revoke(request):
	if request.method != 'POST':
		return redirect('profile')
	user = request.user
	user.api_key = None
	user.api_key_created_at = None
	user.api_key_expires_at = None
	user.save(update_fields=['api_key', 'api_key_created_at', 'api_key_expires_at'])
	return redirect('profile')


@login_required
def api_access_done(request):
	raw_key = request.session.pop('api_key_once', None)
	if raw_key is None:
		return redirect('profile')
	return render(request, 'custom_auth/api_access_done.html', {
		'page_title': 'API Key',
		'api_key': raw_key,
	})


@login_required
def password_change(request):
	return render(request, 'custom_auth/password_change_form.html', {'page_title': 'Password Change'})


@login_required
def password_change_done(request):
	return render(request, 'custom_auth/password_change_done.html', {'page_title': 'Password Change Complete'})
