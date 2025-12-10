from django.contrib import admin
from .models import ChunkedUpload


@admin.register(ChunkedUpload)
class ChunkedUploadAdmin(admin.ModelAdmin):
	list_display = ['file_name', 'status', 'progress_percentage', 'owner__email', 'created_at', 'completed_at']
	search_fields = ['file_name', 'owner__email']
	list_filter = ['status', 'is_validated', 'created_at', 'owner__email']
	readonly_fields = ['id', 'owner', 'title', 'file_name', 'file_size', 'file_type', 
		'file_extension', 'chunk_size', 'uploaded_chunks', 'total_chunks', 'bytes_uploaded', 
		'temp_file_path', 'final_file_path', 'status', 'metadata', 'created_at', 
		'updated_at', 'completed_at', 'is_validated', 'validation_error']
	
	class Meta:
		model = ChunkedUpload
