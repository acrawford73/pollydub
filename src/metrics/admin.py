from django.contrib import admin
from .models import Metric, MetricType, MetricApp


@admin.register(Metric)
class MetricAdmin(admin.ModelAdmin):
	list_display = ['id', 'metric_app__app_name', 'metric_type__type_name', 'owner__email', 'created_at']
	#search_fields = ['metric_app']
	list_filter = ['metric_app__app_name', 'metric_type__type_name', 'owner__email']
	readonly_fields = ['id', 'metric_app', 'metric_type', 'metadata', 'owner', 'created_at']
	class Meta:
		model = Metric


@admin.register(MetricType)
class MetricTypeAdmin(admin.ModelAdmin):
	list_display = ['type_name']
	search_fields = ['type_name']
	list_filter = ['type_name']
	class Meta:
		model = MetricType


@admin.register(MetricApp)
class MetricAppAdmin(admin.ModelAdmin):
	list_display = ['app_name']
	search_fields = ['app_name']
	list_filter = ['app_name']
	class Meta:
		model = MetricApp
