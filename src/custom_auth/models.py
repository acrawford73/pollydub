import uuid

from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
from django.utils.translation import gettext_lazy as _
from django.conf import settings

# https://testdriven.io/blog/django-custom-user-model/



class SuspensionReason(models.Model):
	""" User model for listing suspension reasons. """
	id = models.SmallAutoField(primary_key=True)
	reason = models.CharField(max_length=255, default="", null=False, blank=False, unique=True)
	description = models.TextField(default="", null=True, blank=True)
	class Meta:
		ordering = ['reason']
	def __str__(self):
		return self.reason


class CustomUserManager(UserManager):
	"""
	Custom user manager for the custom authentication system.
	"""
	def _create_user(self, email, password, **extra_fields):
		if not email:
			raise ValueError("Email must be set")
		email = self.normalize_email(email)
		user = self.model(email=email, **extra_fields)
		user.set_password(password)
		user.save(using=self._db)
		return user

	def create_user(self, email, password=None, **extra_fields):
		extra_fields.setdefault("is_staff", False)
		extra_fields.setdefault("is_superuser", False)
		return self._create_user(email, password, **extra_fields)

	def create_superuser(self, email, password, **extra_fields):
		extra_fields.setdefault("is_staff", True)
		extra_fields.setdefault("is_superuser", True)
		if extra_fields.get("is_staff") is not True:
			raise ValueError("Superuser must have is_staff=True.")
		if extra_fields.get("is_superuser") is not True:
			raise ValueError("Superuser must have is_superuser=True.")
		return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
	"""
	User model for the custom authentication system.
	"""
	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	username = None
	email = models.EmailField(_("email address"), unique=True,)

	api_key = models.CharField(max_length=128, null=True, blank=True)
	api_key_created_at = models.DateTimeField(null=True, blank=True)
	api_key_expires_at = models.DateTimeField(null=True, blank=True)

	suspension = models.BooleanField(default=False, help_text='If enabled, user cannot upload new media. Existing processed files will remain available.')
	suspension_reason = models.ForeignKey(SuspensionReason, on_delete=models.PROTECT, related_name='users', null=True, blank=True, help_text='Why, oh why, must they persist?')
	suspension_start_date = models.DateTimeField(null=True, blank=True, help_text='Date and time when the suspension was applied.')
	suspension_end_date = models.DateTimeField(null=True, blank=True, help_text='Date and time when the suspension will end.')

	objects = CustomUserManager()
	USERNAME_FIELD = "email"
	REQUIRED_FIELDS = []

	def revoke_api_access(self):
		self.api_key = None
		self.api_key_created_at = None
		self.api_key_expires_at = None
		self.save(update_fields=['api_key', 'api_key_created_at', 'api_key_expires_at'])

	def __str__(self):
		return self.email


class UserProfile(models.Model):
	"""
	User profile model for the custom authentication system.
	"""
	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
	bio = models.TextField()
	profanity_filter = models.ForeignKey(
		'dictionaries.ProfanityFilter',
		on_delete=models.PROTECT,
		null=True,
		blank=True,
		related_name='user_profiles',
		help_text='User preference; None disables profanity filtering.',
	)
	def __str__(self):
		return f"{self.__class__.__name__} object for {self.user}"
