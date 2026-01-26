from django.shortcuts import render, get_object_or_404
from django.urls import reverse_lazy
from django.contrib.auth.models import User

### Rest Framework
from rest_framework.response import Response
from rest_framework.reverse import reverse, reverse_lazy
from rest_framework.views import APIView
from rest_framework import generics
from rest_framework import filters
from rest_framework.renderers import JSONRenderer, BrowsableAPIRenderer
from django_filters.rest_framework import DjangoFilterBackend

from uploads.models import ChunkedUpload
from files.models import Media, MediaFormat
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment
from dubs.models import Dub
from encodes.models import Encode
from languages.models import Language

from .serializers import MediaSerializerList, MediaSerializerDetail, MediaSerializerStatus, MediaFormatSerializerList
from .serializers import TranscriptionSerializerList, TranscriptionSerializerDetail, TranscriptionSerializerStatus, TranscriptionSegmentSerializerList
from .serializers import TranslationSerializerList, TranslationSerializerDetail, TranslationSerializerStatus, TranslationSegmentSerializerList
from .serializers import DubSerializerList, DubSerializerDetail, DubSerializerStatus
from .serializers import EncodeSerializerList, EncodeSerializerDetail, EncodeSerializerStatus
from .serializers import ChunkedUploadSerializerList, ChunkedUploadSerializerDetail, ChunkedUploadSerializerStatus
from .serializers import LanguageSerializerList

# Make sure select_related() is used on foreign key fields


# Uploads

class ChunkedUploadListAPI(generics.ListAPIView):
	""" API for media upload in a user's account. """
	serializer_class = ChunkedUploadSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'is_validated']
	ordering_fields = ['created']
	ordering = ['-created']
	
	def get_queryset(self):
		return ChunkedUpload.objects.filter(owner=self.request.user)


class ChunkedUploadDetailAPI(generics.RetrieveAPIView):
	""" API for specific media upload detail in a user's account. """
	serializer_class = ChunkedUploadSerializerDetail
	pagination_class = None
	fields = '__all__'
	
	def get_queryset(self):
		return ChunkedUpload.objects.filter(owner=self.request.user)
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = ChunkedUploadSerializerDetail(query)
		return Response(serializer.data)


class ChunkedUploadStatusAPI(generics.RetrieveAPIView):
	""" API for specific media upload status in a user's account. """
	serializer_class = ChunkedUploadSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	
	def get_queryset(self):
		return ChunkedUpload.objects.filter(owner=self.request.user)
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = ChunkedUploadSerializerStatus(query)
		return Response(serializer.data)


# Media

class MediaListAPI(generics.ListAPIView):
	""" API for media list in a user's account. """
	serializer_class = MediaSerializerList
	#renderer_classes = [JSONRenderer, BrowsableAPIRenderer]
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'media_type', 'original_language']
	ordering_fields = ['created']
	ordering = ['-created']
	
	def get_queryset(self):
		return Media.objects.filter(owner=self.request.user).select_related('original_language', 'content_type')


class MediaDetailAPI(generics.RetrieveAPIView):
	""" API for specific media detail in a user's account. """
	serializer_class = MediaSerializerDetail
	pagination_class = None
	fields = '__all__'
	
	def get_queryset(self):
		qs = super().get_queryset()
		qs = qs.filter(owner=self.request.user)
		qs = qs.select_related('original_language', 'content_type')
		# get the language field from the transcriptions, translations, and encodes
		qs = qs.annotate(
			original_language_name=F('captions__original_language__language_code'),
			target_language_name=F('translations__target_language__language_code'),
		)
		return qs
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = MediaSerializerDetail(query)
		return Response(serializer.data)


class MediaStatusAPI(generics.RetrieveAPIView):
	""" API for specific media status in a user's account. """
	serializer_class = MediaSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	
	def get_queryset(self):
		return Media.objects.filter(owner=self.request.user)
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = MediaSerializerStatus(query)
		return Response(serializer.data)


class MediaFormatAPI(generics.ListAPIView):
	""" API for media formats. """
	queryset = MediaFormat.objects.all()
	serializer_class = MediaFormatSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['media_type']
	ordering_fields = ['media_format']
	ordering = ['media_format']


# Transcription

class TranscriptionListAPI(generics.ListAPIView):
	""" API for list of transcriptions. """
	serializer_class = TranscriptionSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'original_language__language_code']
	ordering_fields = ['created']
	ordering = ['-created']
	
	def get_queryset(self):
		return Transcription.objects.filter(owner=self.request.user).select_related('original_language')


class TranscriptionDetailAPI(generics.RetrieveAPIView):
	""" API for specific transcription detail. """
	serializer_class = TranscriptionSerializerDetail
	pagination_class = None
	fields = '__all__'
	
	def get_queryset(self):
		return Transcription.objects.filter(owner=self.request.user).select_related('original_language')
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = TranscriptionSerializerDetail(query)
		return Response(serializer.data)


class TranscriptionStatusAPI(generics.RetrieveAPIView):
	""" API for specific transcription status. """
	serializer_class = TranscriptionSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	
	def get_queryset(self):
		return Transcription.objects.filter(owner=self.request.user)
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = TranscriptionSerializerStatus(query)
		return Response(serializer.data)


# Translation

class TranslationListAPI(generics.ListAPIView):
	""" API for list of translations. """
	serializer_class = TranslationSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'target_language']
	ordering_fields = ['created']
	ordering = ['-created']
	
	def get_queryset(self):
		return Translation.objects.filter(owner=self.request.user).select_related('target_language')


class TranslationDetailAPI(generics.RetrieveAPIView):
	""" API for specific translation detail. """
	serializer_class = TranslationSerializerDetail
	pagination_class = None
	fields = '__all__'
	
	def get_queryset(self):
		return Translation.objects.filter(owner=self.request.user).select_related('target_language')
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = TranslationSerializerDetail(query)
		return Response(serializer.data)


class TranslationStatusAPI(generics.RetrieveAPIView):
	""" API for specific translation status. """
	serializer_class = TranslationSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	
	def get_queryset(self):
		return Translation.objects.filter(owner=self.request.user)
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = TranslationSerializerStatus(query)
		return Response(serializer.data)


# Dub

class DubListAPI(generics.ListAPIView):
	""" API for list of encodes. """
	serializer_class = DubSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status']
	ordering_fields = ['created_at']
	ordering = ['-created_at']
	
	def get_queryset(self):
		return Dub.objects.filter(owner=self.request.user).select_related('target_language')


class DubDetailAPI(generics.RetrieveAPIView):
	""" API for specific encode detail. """
	serializer_class = DubSerializerDetail
	pagination_class = None
	fields = '__all__'
	
	def get_queryset(self):
		return Dub.objects.filter(owner=self.request.user).select_related('target_language')
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = DubSerializerDetail(query)
		return Response(serializer.data)


class DubStatusAPI(generics.RetrieveAPIView):
	""" API for specific encode status. """
	serializer_class = DubSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	
	def get_queryset(self):
		return Dub.objects.filter(owner=self.request.user)
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = DuberializerStatus(query)
		return Response(serializer.data)


# Encode

class EncodeListAPI(generics.ListAPIView):
	""" API for list of encodes. """
	serializer_class = EncodeSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'target_language', 'caption_type', 'stt_type']
	ordering_fields = ['created']
	ordering = ['-created']
	
	def get_queryset(self):
		return Encode.objects.filter(owner=self.request.user).select_related('target_language')


class EncodeDetailAPI(generics.RetrieveAPIView):
	""" API for specific encode detail. """
	serializer_class = EncodeSerializerDetail
	pagination_class = None
	fields = '__all__'
	
	def get_queryset(self):
		return Encode.objects.filter(owner=self.request.user).select_related('target_language')
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = EncodeSerializerDetail(query)
		return Response(serializer.data)


class EncodeStatusAPI(generics.RetrieveAPIView):
	""" API for specific encode status. """
	serializer_class = EncodeSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	
	def get_queryset(self):
		return Encode.objects.filter(owner=self.request.user)
	
	def get(self, request, pk, format=None):
		query = self.get_object()
		serializer = EncodeSerializerStatus(query)
		return Response(serializer.data)


# Language

class LanguageListAPI(generics.ListAPIView):
	""" API for supported languages. """
	queryset = Language.objects.filter(enabled=True)
	serializer_class = LanguageSerializerList
	ordering_fields = ['language_code', 'language_name']
	ordering = ['language_name']

	def get_queryset(self):
		return Language.objects.select_related('font')
