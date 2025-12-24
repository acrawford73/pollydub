from datetime import datetime
from collections import OrderedDict

from encodes.models import Encode
from uploads.models import ChunkedUpload
from languages.models import Language, Font
from files.models import Media, VideoFormat, AudioFormat
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment

from rest_framework import serializers
from rest_framework.renderers import JSONRenderer, BrowsableAPIRenderer
from rest_framework.permissions import IsAdminUser


# Uploads
class ChunkedUploadSerializerList(serializers.ModelSerializer):
	class Meta:
		model = ChunkedUpload
		fields = ['id', 'title', 'file_name', 'final_file_path', 
			'created_at', 'updated_at', 'completed_at', 'status', 'is_validated']

class ChunkedUploadSerializerDetail(serializers.ModelSerializer):
	class Meta:
		model = ChunkedUpload
		fields = '__all__'

class ChunkedUploadSerializerStatus(serializers.ModelSerializer):
	""" Transcription model status. """
	class Meta:
		model = ChunkedUpload
		fields = ['id', 'status']


# Transcriptions
class TranscriptionSerializerList(serializers.ModelSerializer):
	class Meta:
		model = Transcription
		fields = ['id', 'media', 'original_language', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status']

class TranscriptionSerializerNested(serializers.ModelSerializer):
	""" Nested serializer for use in MediaSerializerDetail (excludes media to avoid circular reference). """
	class Meta:
		model = Transcription
		fields = ['id', 'original_language', 'status']

class TranscriptionSegmentSerializerList(serializers.ModelSerializer):
	class Meta:
		model = TranscriptionSegment
		fields = ['idx', 'start', 'end', 'text']

class TranscriptionSerializerDetail(serializers.ModelSerializer):
	segments = TranscriptionSegmentSerializerList(many=True, source='transcription_segments')
	class Meta:
		model = Transcription
		fields = ['id', 'media', 'original_language', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status', 'segments']

class TranscriptionSerializerStatus(serializers.ModelSerializer):
	""" Transcription model status. """
	class Meta:
		model = Transcription
		fields = ['id', 'status']


# Translations
class TranslationSerializerList(serializers.ModelSerializer):
	class Meta:
		model = Translation
		fields = ['id', 'media', 'target_language', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status']

class TranslationSerializerNested(serializers.ModelSerializer):
	""" Nested serializer for use in MediaSerializerDetail (excludes media to avoid circular reference). """
	class Meta:
		model = Translation
		fields = ['id', 'target_language', 'status']

class TranslationSegmentSerializerList(serializers.ModelSerializer):
	class Meta:
		model = TranslationSegment
		fields = ['idx', 'start', 'end', 'text']

class TranslationSerializerDetail(serializers.ModelSerializer):
	segments = TranslationSegmentSerializerList(many=True, source='translation_segments')
	class Meta:
		model = Translation
		fields = ['id', 'media', 'target_language', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status', 'segments']

class TranslationSerializerStatus(serializers.ModelSerializer):
	""" Translation model status. """
	class Meta:
		model = Translation
		fields = ['id', 'status']


# Encodes
class EncodeSerializerList(serializers.ModelSerializer):
	class Meta:
		model = Encode
		fields = ['id', 'media', 'file_name', 'encode_profile', 
			'metadata', 'checksum_sha256', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status']

class EncodeSerializerNested(serializers.ModelSerializer):
	""" Nested serializer for use in MediaSerializerDetail (excludes media to avoid circular reference). """
	class Meta:
		model = Encode
		fields = ['id', 'status']

class EncodeSerializerDetail(serializers.ModelSerializer):
	class Meta:
		model = Encode
		fields = '__all__'

class EncodeSerializerStatus(serializers.ModelSerializer):
	""" Encode model status. """
	class Meta:
		model = Encode
		fields = ['id', 'status']


# Languages
class LanguageFontSerializerList(serializers.ModelSerializer):
	class Meta:
		model = Font
		fields = ['font_name']

class LanguageSerializerList(serializers.ModelSerializer):
	""" Languages supported by the platform. """
	font = LanguageFontSerializerList(source='font_name')
	class Meta:
		model = Language
		fields = ['language_name', 'code_iso_639_1', 'font', 'enabled']


# Media Files
class MediaSerializerList(serializers.ModelSerializer):
	""" Media model list. """
	class Meta:
		model = Media
		fields = ['id', 'title', 'media_file', 'audio_file', 'is_video',
			'checksum_sha256', 'created', 'updated', 'status']

class MediaSerializerDetail(serializers.ModelSerializer):
	""" Media model detail. """
	# Also add the transcription and translation models to the detail serializer
	transcription = TranscriptionSerializerNested(many=True, source='captions', read_only=True)
	translation = TranslationSerializerNested(many=True, source='translations', read_only=True)
	encode = EncodeSerializerNested(many=True, source='encodes', read_only=True)
	class Meta:
		model = Media
		fields = ['id', 'title', 'media_file', 'audio_file', 'is_video',
			'checksum_sha256', 'created', 'updated', 'status', 
			'transcription', 'translation', 'encode']

class MediaSerializerStatus(serializers.ModelSerializer):
	""" Media model status. """
	class Meta:
		model = Media
		fields = ['id', 'status']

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
