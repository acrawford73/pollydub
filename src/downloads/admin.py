from django.contrib import admin
# from downloads.models import Download, DownloadPlatform


# @admin.register(Download)
# class DownloadAdmin(admin.ModelAdmin):
# 	list_display = ['id', 'download_url', 'status', 'created_at', 'updated_at']
# 	list_filter = ['status', 'owner__email']
# 	readonly_fields = ['id', 'owner', 'download_url', 'runtime', 'created_at', 'updated_at', 'is_validated', 'validation_error']
# 	class Meta:
# 		model = Download


# @admin.register(DownloadPlatform)
# class PlatformAdmin(admin.ModelAdmin):
# 	list_display = ['platform_name', 'description', 'enabled']
# 	readonly_fields = ['id']
# 	class Meta:
# 		model = DownloadPlatform
