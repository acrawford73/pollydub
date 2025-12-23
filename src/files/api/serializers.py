from datetime import datetime
from rest_framework import serializers
from collections import OrderedDict

from files.models import Media, VideoFormat, AudioFormat
from languages.models import Language

from rest_framework import serializers
from rest_framework.renderers import JSONRenderer, BrowsableAPIRenderer
from rest_framework.permissions import IsAdminUser


class MediaSerializerList(serializers.ModelSerializer):
	class Meta:
		model = Media
		fields = ['id', 'title', 'media_file', 'audio_file', 
			'is_video', 'metadata', 'checksum_sha256', 'created', 'updated', 'status']


class MediaSerializerDetail(serializers.ModelSerializer):
	class Meta:
		model = Media
		fields = '__all__'


class VideoFormatSerializerList(serializers.ModelSerializer):
	class Meta:
		model = VideoFormat
		fields = '__all__'


class AudioFormatSerializerList(serializers.ModelSerializer):
	class Meta:
		model = AudioFormat
		fields = '__all__'


class LanguageSerializerList(serializers.ModelSerializer):
	class Meta:
		model = Language
		fields = '__all__'
