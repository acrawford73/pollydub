from datetime import datetime
from collections import OrderedDict

from uploads.models import ChunkedUpload
from languages.models import Language, Font
from files.models import Media, MediaFormat
from transcriptions.models import Transcription, TranscriptionSegment
from translations.models import Translation, TranslationSegment
from encodes.models import Encode, EncodeProfile
from dubs.models import Dub

from rest_framework import serializers
from rest_framework.renderers import JSONRenderer, BrowsableAPIRenderer
from rest_framework.permissions import IsAdminUser


# Uploads

class ChunkedUploadSerializerList(serializers.ModelSerializer):
	""" Upload list for a user's account. """
	class Meta:
		model = ChunkedUpload
		fields = ['id', 'title', 'file_name', 'final_file_path', 
			'created_at', 'updated_at', 'completed_at', 'status', 'is_validated']


class ChunkedUploadSerializerDetail(serializers.ModelSerializer):
	""" Upload detail for a user's account. """
	class Meta:
		model = ChunkedUpload
		fields = '__all__'


class ChunkedUploadSerializerStatus(serializers.ModelSerializer):
	""" Upload status for a user's account. """
	class Meta:
		model = ChunkedUpload
		fields = ['id', 'status']


# Transcriptions

class TranscriptionSerializerList(serializers.ModelSerializer):
	""" Transcription list from a user's account. """
	original_language = serializers.CharField(source='original_language.language_code', read_only=True)
	class Meta:
		model = Transcription
		fields = ['id', 'media', 'original_language', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status']


class TranscriptionSerializerNested(serializers.ModelSerializer):
	""" Nested serializer for use in MediaSerializerDetail (excludes media to avoid circular reference). """
	original_language = serializers.CharField(source='original_language.language_code', read_only=True)
	class Meta:
		model = Transcription
		fields = ['id', 'original_language', 'status']


class TranscriptionSegmentSerializerList(serializers.ModelSerializer):
	""" Transcription segment list from a user's account. """
	class Meta:
		model = TranscriptionSegment
		fields = ['idx', 'start', 'end', 'text']


class TranscriptionSerializerDetail(serializers.ModelSerializer):
	""" Transcription detail from a user's account. """
	segments = TranscriptionSegmentSerializerList(many=True, source='transcription_segments')
	original_language = serializers.CharField(source='original_language.language_code', read_only=True)
	class Meta:
		model = Transcription
		fields = ['id', 'media', 'original_language', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status', 'segments']


class TranscriptionSerializerStatus(serializers.ModelSerializer):
	""" Transcription status from a user's account. """
	class Meta:
		model = Transcription
		fields = ['id', 'status']


# Translations

class TranslationSerializerList(serializers.ModelSerializer):
	""" Translation list from a user's account. """
	target_language = serializers.CharField(source='target_language.language_code', read_only=True)
	class Meta:
		model = Translation
		fields = ['id', 'media', 'target_language', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status']


class TranslationSerializerNested(serializers.ModelSerializer):
	""" Nested serializer for use in MediaSerializerDetail (excludes media to avoid circular reference). """
	target_language = serializers.CharField(source='target_language.language_code', read_only=True)
	class Meta:
		model = Translation
		fields = ['id', 'target_language', 'status']


class TranslationSegmentSerializerList(serializers.ModelSerializer):
	""" Translated segment list from a user's account. """
	class Meta:
		model = TranslationSegment
		fields = ['idx', 'start', 'end', 'text']


class TranslationSerializerDetail(serializers.ModelSerializer):
	""" Translation detail from a user's account. """
	target_language = serializers.CharField(source='target_language.language_code', read_only=True)
	segments = TranslationSegmentSerializerList(many=True, source='translation_segments')
	class Meta:
		model = Translation
		fields = ['id', 'media', 'target_language', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status', 'segments']


class TranslationSerializerStatus(serializers.ModelSerializer):
	""" Translation status from a user's account. """
	class Meta:
		model = Translation
		fields = ['id', 'status']


# Encodes

class EncodeSerializerList(serializers.ModelSerializer):
	""" Encode list from a user's account."""
	target_language = serializers.CharField(source='target_language.language_code', read_only=True)
	class Meta:
		model = Encode
		fields = ['id', 'media', 'encode_file', 
			'target_language', 'subtitle_type', 'stt_type', 'dub_type',
			'checksum_sha256', 'started_at', 'finished_at', 'runtime', 'created_at', 'updated_at', 'status']

class EncodeSerializerNested(serializers.ModelSerializer):
	""" Nested serializer for use in MediaSerializerDetail (excludes media to avoid circular reference). """
	target_language = serializers.CharField(source='target_language.language_code', read_only=True)
	class Meta:
		model = Encode
		fields = ['id', 'stt_type', 'subtitle_type', 'dub_type', 'target_language', 'status']

class EncodeSerializerDetail(serializers.ModelSerializer):
	""" Encode detail from a user's account. """
	target_language = serializers.CharField(source='target_language.language_code', read_only=True)
	class Meta:
		model = Encode
		fields = ['id', 'media', 'encode_file', 'encode_profile', 
			'target_language', 'subtitle_type', 'stt_type', 'dub_type',
			'metadata', 'checksum_sha256', 'started_at', 'finished_at', 
			'runtime', 'created_at', 'updated_at', 'status', 'last_error']

class EncodeSerializerStatus(serializers.ModelSerializer):
	""" Encode status from a user's account. """
	class Meta:
		model = Encode
		fields = ['id', 'status']


# Dubs

class DubSerializerList(serializers.ModelSerializer):
	""" Dub list from a user's account."""
	target_language = serializers.CharField(source='target_language.language_code', read_only=True)
	voice = serializers.CharField(source='voice.voice_name_kokoro', read_only=True)
	class Meta:
		model = Dub
		fields = ['id', 'media', 'dub_file_preview', 'dub_file_voiceover', 'dub_file', 'target_language', 'voice',
			'started_at', 'finished_at', 'runtime', 'created_at', 'updated_at', 'status']


class DubSerializerNested(serializers.ModelSerializer):
	""" Nested serializer for use in MediaSerializerDetail (excludes media to avoid circular reference). """
	target_language = serializers.CharField(source='target_language.language_code', read_only=True)
	voice = serializers.CharField(source='voice.voice_name_kokoro', read_only=True)
	class Meta:
		model = Dub
		fields = ['id', 'target_language', 'voice','status']


class DubSerializerDetail(serializers.ModelSerializer):
	""" Dub detail from a user's account. """
	target_language = serializers.CharField(source='target_language.language_code', read_only=True)
	voice = serializers.CharField(source='voice.voice_name_kokoro', read_only=True)
	class Meta:
		model = Dub
		fields = ['id', 'media', 'dub_file_preview', 'dub_file_voiceover', 'dub_file', 'target_language', 'voice',
			'started_at', 'finished_at', 'runtime', 'created_at', 'updated_at', 'status', 'last_error']


class DubSerializerStatus(serializers.ModelSerializer):
	""" Dub status from a user's account. """
	class Meta:
		model = Dub
		fields = ['id', 'status']


# Media Files

class MediaSerializerList(serializers.ModelSerializer):
	""" Media model list from a user's account. """
	original_language = serializers.CharField(source='original_language.language_code', read_only=True)
	class Meta:
		model = Media
		fields = ['id', 'title', 'media_file', 'audio_file', 'audio_file_dub', 'media_type',
			'original_language', 'checksum_sha256', 'created_at', 'updated_at', 'status']


class MediaSerializerDetail(serializers.ModelSerializer):
	""" Media model detail from a user's account. """
	transcriptions = TranscriptionSerializerNested(many=True, source='captions', read_only=True)
	translations = TranslationSerializerNested(many=True, read_only=True)
	encodes = EncodeSerializerNested(many=True, read_only=True)
	dubs = DubSerializerNested(many=True, read_only=True)
	original_language = serializers.CharField(source='original_language.language_code', read_only=True)
	class Meta:
		model = Media
		fields = ['id', 'title', 'description', 'media_file', 'audio_file', 'audio_file_dub', 'media_type',
			'original_language', 'metadata', 'checksum_sha256', 'created_at', 'updated_at', 'status', 
			'transcriptions', 'translations', 'encodes', 'dubs']


class MediaSerializerStatus(serializers.ModelSerializer):
	""" Media model status from a user's account. """
	class Meta:
		model = Media
		fields = ['id', 'status']


class MediaFormatSerializerList(serializers.ModelSerializer):
	""" Video formats supported by the platform. """
	class Meta:
		model = MediaFormat
		fields = ['media_format', 'media_format_name', 'media_type']


# Languages

class LanguageSerializerList(serializers.ModelSerializer):
	""" Languages supported by the platform. """
	font = serializers.CharField(source='font.font_name', read_only=True)
	font_style = serializers.CharField(source='font.font_style.style', read_only=True)
	font_size = serializers.CharField(source='font.font_size', read_only=True)
	class Meta:
		model = Language
		fields = ['language_name', 'language_name_native', 'language_code', 'font', 
			'font_style', 'font_size', 'transcribe', 'en_to_foreign', 'foreign_to_en', 
			'foreign_to_foreign', 'dub', 'rtl', 'script', 'locale', 'enabled']
