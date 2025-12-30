import logging
logger = logging.getLogger(__name__)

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

from files.models import Media, MediaFormat
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment
from encodes.models import Encode
from uploads.models import ChunkedUpload
from languages.models import Language

from .serializers import MediaSerializerList, MediaSerializerDetail, MediaSerializerStatus, MediaFormatSerializerList
from .serializers import TranscriptionSerializerList, TranscriptionSerializerDetail, TranscriptionSerializerStatus, TranscriptionSegmentSerializerList
from .serializers import TranslationSerializerList, TranslationSerializerDetail, TranslationSerializerStatus, TranslationSegmentSerializerList
from .serializers import EncodeSerializerList, EncodeSerializerDetail, EncodeSerializerStatus
from .serializers import ChunkedUploadSerializerList, ChunkedUploadSerializerDetail, ChunkedUploadSerializerStatus
from .serializers import LanguageSerializerList


# Include APIs for media that is processing - search by media.id and status


class ChunkedUploadListAPI(generics.ListAPIView):
	""" API for media upload in a user's account. """
	queryset = ChunkedUpload.objects.filter(owner=request.user)
	serializer_class = ChunkedUploadSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'is_validated']
	ordering_fields = ['created']
	ordering = ['-created']

class ChunkedUploadDetailAPI(generics.RetrieveAPIView):
	""" API for specific media upload detail in a user's account. """
	serializer_class = ChunkedUploadSerializerDetail
	pagination_class = None
	fields = '__all__'
	def get(self, request, pk, format=None):
		query = ChunkedUpload.objects.get(pk=pk, owner=request.user)
		serializer = ChunkedUploadSerializerDetail(query)
		return Response(serializer.data)

class ChunkedUploadStatusAPI(generics.RetrieveAPIView):
	""" API for specific media upload status in a user's account. """
	serializer_class = ChunkedUploadSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = ChunkedUpload.objects.get(pk=pk, owner=request.user)
		serializer = ChunkedUploadSerializerStatus(query)
		return Response(serializer.data)


class MediaListAPI(generics.ListAPIView):
	""" API for media list in a user's account. """
	queryset = Media.objects.filter(owner=request.user)
	serializer_class = MediaSerializerList
	#renderer_classes = [JSONRenderer, BrowsableAPIRenderer]
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'media_type']
	ordering_fields = ['created']
	ordering = ['-created']

class MediaDetailAPI(generics.RetrieveAPIView):
	""" API for specific media detail in a user's account. """
	serializer_class = MediaSerializerDetail
	pagination_class = None
	fields = '__all__'
	def get(self, request, pk, format=None):
		query = Media.objects.get(pk=pk, owner=request.user)
		serializer = MediaSerializerDetail(query)
		return Response(serializer.data)

class MediaStatusAPI(generics.RetrieveAPIView):
	""" API for specific media status in a user's account. """
	serializer_class = MediaSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = Media.objects.get(pk=pk, owner=request.user)
		serializer = MediaSerializerStatus(query)
		return Response(serializer.data)

class MediaFormatAPI(generics.ListAPIView):
	""" API for media formats. """
	queryset = MediaFormat.objects.filter(owner=request.user)
	serializer_class = MediaFormatSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['media_type']
	ordering_fields = ['media_format']
	ordering = ['media_format']


class TranscriptionListAPI(generics.ListAPIView):
	""" API for list of transcriptions. """
	queryset = Transcription.objects.filter(owner=request.user)
	serializer_class = TranscriptionSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'original_language__language_code']
	ordering_fields = ['created']
	ordering = ['-created']

class TranscriptionDetailAPI(generics.RetrieveAPIView):
	""" API for specific transcription detail. """
	serializer_class = TranscriptionSerializerDetail
	pagination_class = None
	fields = '__all__'
	def get(self, request, pk, format=None):
		query = Transcription.objects.get(pk=pk, owner=request.user)
		serializer = TranscriptionSerializerDetail(query)
		return Response(serializer.data)

class TranscriptionStatusAPI(generics.RetrieveAPIView):
	""" API for specific transcription status. """
	serializer_class = TranscriptionSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = Transcription.objects.get(pk=pk, owner=request.user)
		serializer = TranscriptionSerializerStatus(query)
		return Response(serializer.data)


class TranslationListAPI(generics.ListAPIView):
	""" API for list of translations. """
	queryset = Translation.objects.filter(owner=request.user)
	serializer_class = TranslationSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'target_language']
	ordering_fields = ['created']
	ordering = ['-created']

class TranslationDetailAPI(generics.RetrieveAPIView):
	""" API for specific translation detail. """
	serializer_class = TranslationSerializerDetail
	pagination_class = None
	fields = '__all__'
	def get(self, request, pk, format=None):
		query = Translation.objects.get(pk=pk, owner=request.user)
		serializer = TranslationSerializerDetail(query)
		return Response(serializer.data)

class TranslationStatusAPI(generics.RetrieveAPIView):
	""" API for specific translation status. """
	serializer_class = TranslationSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = Translation.objects.get(pk=pk, owner=request.user)
		serializer = TranslationSerializerStatus(query)
		return Response(serializer.data)


class EncodeListAPI(generics.ListAPIView):
	""" API for list of encodes. """
	queryset = Encode.objects.filter(owner=request.user)
	serializer_class = EncodeSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status']
	ordering_fields = ['created']
	ordering = ['-created']

class EncodeDetailAPI(generics.RetrieveAPIView):
	""" API for specific encode detail. """
	serializer_class = EncodeSerializerDetail
	pagination_class = None
	fields = '__all__'
	def get(self, request, pk, format=None):
		query = Encode.objects.get(pk=pk, owner=request.user)
		serializer = EncodeSerializerDetail(query)
		return Response(serializer.data)

class EncodeStatusAPI(generics.RetrieveAPIView):
	""" API for specific encode status. """
	serializer_class = EncodeSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = Encode.objects.get(pk=pk, owner=request.user)
		serializer = EncodeSerializerStatus(query)
		return Response(serializer.data)


class LanguageListAPI(generics.ListAPIView):
	""" API for supported languages. """
	queryset = Language.objects.filter(enabled=True)
	serializer_class = LanguageSerializerList
	ordering_fields = ['language_code', 'language_name']
	ordering = ['language_name']
