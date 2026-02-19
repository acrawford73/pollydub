from django.contrib import admin

from .models import LoggerConfig


@admin.register(LoggerConfig)
class LoggerConfigAdmin(admin.ModelAdmin):
	list_display = ['name', 'level']
	search_fields = ['name', 'level']
	class Meta:
		model = LoggerConfig
