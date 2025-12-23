from datetime import datetime
from rest_framework import serializers
from collections import OrderedDict

from encodes.models import Encode
from languages.models import Language
from files.models import Media, VideoFormat, AudioFormat
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment

from rest_framework import serializers
from rest_framework.renderers import JSONRenderer, BrowsableAPIRenderer
from rest_framework.permissions import IsAdminUser


# Media Files
class MediaSerializerList(serializers.ModelSerializer):
	""" Media model list. """
	class Meta:
		model = Media
		fields = ['id', 'title', 'media_file', 'audio_file', 'is_video',
			'metadata', 'checksum_sha256', 'created', 'updated', 'status']


class MediaSerializerDetail(serializers.ModelSerializer):
	""" Media model detail. """
	class Meta:
		model = Media
		fields = '__all__'


class VideoFormatSerializerList(serializers.ModelSerializer):
	""" Video formats supported by the platform. """
	class Meta:
		model = VideoFormat
		fields = ['video_format', 'video_format_name']


class AudioFormatSerializerList(serializers.ModelSerializer):
	""" Audio formats supported by the platform. """
	class Meta:
		model = AudioFormat
		fields = ['vaudio_format', 'audio_format_name']


# Transcriptions
class TranscriptionSerializerList(serializers.ModelSerializer):
	class Meta:
		model = Transcription
		fields = ['id', 'media__id', 'media__title', 'original_language', 
			'started_at', 'finished_at', 'runtime', 'created_at', 'updated_at', 'status']

class TranscriptionSegmentSerializerList(serializers.ModelSerializer):
	class Meta:
		model = TranscriptionSegment
		fields = ['idx', 'start', 'end', 'text']

class TranscriptionSerializerDetail(serializers.ModelSerializer):
	segments = TranscriptionSegmentSerializerList(many=True)
	class Meta:
		model = Transcription
		fields = ['id', 'media__id', 'media__title', 'original_language', 
			'started_at', 'finished_at', 'runtime', 'created_at', 'updated_at', 'status', 'segments']


# Translations
class TranslationSerializerList(serializers.ModelSerializer):
	class Meta:
		model = Translation
		fields = ['id', 'media__id', 'media__title', 'target_language', 
			'started_at', 'finished_at', 'runtime', 'created_at', 'updated_at', 'status']

class TranslationSegmentSerializerList(serializers.ModelSerializer):
	class Meta:
		model = TranslationSegment
		fields = ['idx', 'start', 'end', 'text']

class TranslationSerializerDetail(serializers.ModelSerializer):
	segments = TranslationSegmentSerializerList(many=True)
	class Meta:
		model = Translation
		fields = ['id', 'media__id', 'media__title', 'target_language', 
			'started_at', 'finished_at', 'runtime', 'created_at', 'updated_at', 'status', 'segments']


# Encodes
class EncodeSerializerList(serializers.ModelSerializer):
	class Meta:
		model = Encode
		fields = ['id', 'media__id', 'media__title', 'file_name', 'encode_profile', 
			'metadata', 'checksum_sha256', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status']

class EncodeSerializerDetail(serializers.ModelSerializer):
	class Meta:
		model = Encode
		fields = '__all__'


# Languages
class LanguageSerializerList(serializers.ModelSerializer):
	""" Languages supported by the platform. """
	class Meta:
		model = Language
		fields = '__all__'
