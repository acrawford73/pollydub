import logging
logger = logging.getLogger(__name__)

from django.shortcuts import render, get_object_or_404
from django.urls import reverse_lazy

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
	queryset = ChunkedUpload.objects.all()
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
		query = ChunkedUpload.objects.get(pk=pk)
		serializer = ChunkedUploadSerializerDetail(query)
		return Response(serializer.data)

class ChunkedUploadStatusAPI(generics.RetrieveAPIView):
	""" API for specific media upload status in a user's account. """
	serializer_class = ChunkedUploadSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = ChunkedUpload.objects.get(pk=pk)
		serializer = ChunkedUploadSerializerStatus(query)
		return Response(serializer.data)


class MediaListAPI(generics.ListAPIView):
	""" API for media list in a user's account. """
	queryset = Media.objects.all()
	serializer_class = MediaSerializerList
	#renderer_classes = [JSONRenderer, BrowsableAPIRenderer]
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'is_video']
	ordering_fields = ['created']
	ordering = ['-created']

class MediaDetailAPI(generics.RetrieveAPIView):
	""" API for specific media detail in a user's account. """
	serializer_class = MediaSerializerDetail
	pagination_class = None
	fields = '__all__'
	def get(self, request, pk, format=None):
		query = Media.objects.get(pk=pk)
		serializer = MediaSerializerDetail(query)
		return Response(serializer.data)

class MediaStatusAPI(generics.RetrieveAPIView):
	""" API for specific media status in a user's account. """
	serializer_class = MediaSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = Media.objects.get(pk=pk)
		serializer = MediaSerializerStatus(query)
		return Response(serializer.data)

class MediaFormatAPI(generics.ListAPIView):
	""" API for media list in a user's account. """
	queryset = MediaFormat.objects.all()
	serializer_class = MediaFormatSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['is_video']
	ordering_fields = ['is_video', 'media_format']
	ordering = ['media_format']


class TranscriptionListAPI(generics.ListAPIView):
	""" API for list of transcriptions. """
	queryset = Transcription.objects.all()
	serializer_class = TranscriptionSerializerList
	filter_backends = [DjangoFilterBackend]
	filterset_fields = ['status', 'original_language']
	ordering_fields = ['created']
	ordering = ['-created']

class TranscriptionDetailAPI(generics.RetrieveAPIView):
	""" API for specific transcription detail. """
	serializer_class = TranscriptionSerializerDetail
	pagination_class = None
	fields = '__all__'
	def get(self, request, pk, format=None):
		query = Transcription.objects.get(pk=pk)
		serializer = TranscriptionSerializerDetail(query)
		return Response(serializer.data)

class TranscriptionStatusAPI(generics.RetrieveAPIView):
	""" API for specific transcription status. """
	serializer_class = TranscriptionSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = Transcription.objects.get(pk=pk)
		serializer = TranscriptionSerializerStatus(query)
		return Response(serializer.data)


class TranslationListAPI(generics.ListAPIView):
	""" API for list of translations. """
	queryset = Translation.objects.all()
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
		query = Translation.objects.get(pk=pk)
		serializer = TranslationSerializerDetail(query)
		return Response(serializer.data)

class TranslationStatusAPI(generics.RetrieveAPIView):
	""" API for specific translation status. """
	serializer_class = TranslationSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = Translation.objects.get(pk=pk)
		serializer = TranslationSerializerStatus(query)
		return Response(serializer.data)


class EncodeListAPI(generics.ListAPIView):
	""" API for list of encodes. """
	queryset = Encode.objects.all()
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
		query = Encode.objects.get(pk=pk)
		serializer = EncodeSerializerDetail(query)
		return Response(serializer.data)

class EncodeStatusAPI(generics.RetrieveAPIView):
	""" API for specific encode status. """
	serializer_class = EncodeSerializerStatus
	pagination_class = None
	fields = ['id', 'status']
	def get(self, request, pk, format=None):
		query = Encode.objects.get(pk=pk)
		serializer = EncodeSerializerStatus(query)
		return Response(serializer.data)


class LanguageListAPI(generics.ListAPIView):
	""" API for supported languages. """
	queryset = Language.objects.filter(enabled=True)
	serializer_class = LanguageSerializerList
	ordering_fields = ['code_iso_639_1', 'language_name']
	ordering = ['language_name']



# ---------------------------------------------------------------

# Helper functions
# The following helper functions are available for identifying the category of the response code.
#  is_informational()  # 1xx
#  is_success()        # 2xx
#  is_redirect()       # 3xx
#  is_client_error()   # 4xx
#  is_server_error()   # 5xx


### HTTP Status Codes
## https://www.django-rest-framework.org/api-guide/status-codes/

# Informational - 1xx
# This class of status code indicates a provisional response. 
# There are no 1xx status codes used in REST framework by default.
# HTTP_100_CONTINUE
# HTTP_101_SWITCHING_PROTOCOLS

# Successful - 2xx
# This class of status code indicates that the client's request was successfully received, understood, and accepted.
# HTTP_200_OK
# HTTP_201_CREATED
# HTTP_202_ACCEPTED
# HTTP_203_NON_AUTHORITATIVE_INFORMATION
# HTTP_204_NO_CONTENT
# HTTP_205_RESET_CONTENT
# HTTP_206_PARTIAL_CONTENT
# HTTP_207_MULTI_STATUS
# HTTP_208_ALREADY_REPORTED
# HTTP_226_IM_USED

# Redirection - 3xx
# This class of status code indicates that further action needs to be taken by the user agent
# in order to fulfill the request.
# HTTP_300_MULTIPLE_CHOICES
# HTTP_301_MOVED_PERMANENTLY
# HTTP_302_FOUND
# HTTP_303_SEE_OTHER
# HTTP_304_NOT_MODIFIED
# HTTP_305_USE_PROXY
# HTTP_306_RESERVED
# HTTP_307_TEMPORARY_REDIRECT
# HTTP_308_PERMANENT_REDIRECT

# Client Error - 4xx
# The 4xx class of status code is intended for cases in which the client seems to have erred. 
# Except when responding to a HEAD request, the server SHOULD include an entity containing an 
# explanation of the error situation, and whether it is a temporary or permanent condition.
# HTTP_400_BAD_REQUEST
# HTTP_401_UNAUTHORIZED
# HTTP_402_PAYMENT_REQUIRED
# HTTP_403_FORBIDDEN
# HTTP_404_NOT_FOUND
# HTTP_405_METHOD_NOT_ALLOWED
# HTTP_406_NOT_ACCEPTABLE
# HTTP_407_PROXY_AUTHENTICATION_REQUIRED
# HTTP_408_REQUEST_TIMEOUT
# HTTP_409_CONFLICT
# HTTP_410_GONE
# HTTP_411_LENGTH_REQUIRED
# HTTP_412_PRECONDITION_FAILED
# HTTP_413_REQUEST_ENTITY_TOO_LARGE
# HTTP_414_REQUEST_URI_TOO_LONG
# HTTP_415_UNSUPPORTED_MEDIA_TYPE
# HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE
# HTTP_417_EXPECTATION_FAILED
# HTTP_422_UNPROCESSABLE_ENTITY
# HTTP_423_LOCKED
# HTTP_424_FAILED_DEPENDENCY
# HTTP_426_UPGRADE_REQUIRED
# HTTP_428_PRECONDITION_REQUIRED
# HTTP_429_TOO_MANY_REQUESTS
# HTTP_431_REQUEST_HEADER_FIELDS_TOO_LARGE
# HTTP_451_UNAVAILABLE_FOR_LEGAL_REASONS

# Server Error - 5xx
# Response status codes beginning with the digit "5" indicate cases in which the server is aware 
# that it has erred or is incapable of performing the request. Except when responding to a HEAD request, 
# the server SHOULD include an entity containing an explanation of the error situation, 
# and whether it is a temporary or permanent condition.
# HTTP_500_INTERNAL_SERVER_ERROR
# HTTP_501_NOT_IMPLEMENTED
# HTTP_502_BAD_GATEWAY
# HTTP_503_SERVICE_UNAVAILABLE
# HTTP_504_GATEWAY_TIMEOUT
# HTTP_505_HTTP_VERSION_NOT_SUPPORTED
# HTTP_506_VARIANT_ALSO_NEGOTIATES
# HTTP_507_INSUFFICIENT_STORAGE
# HTTP_508_LOOP_DETECTED
# HTTP_509_BANDWIDTH_LIMIT_EXCEEDED
# HTTP_510_NOT_EXTENDED
# HTTP_511_NETWORK_AUTHENTICATION_REQUIRED
