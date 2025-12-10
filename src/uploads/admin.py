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

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chunked_uploads')
	
	# File metadata
	# original_file_name = models.CharField(max_length=512)
	title = models.CharField(max_length=512, default="")
	file_name = models.CharField(max_length=512, db_index=True)
	file_size = models.BigIntegerField(default=0)
	file_type = models.CharField(max_length=128, default="")  # MIME type
	file_extension = models.CharField(max_length=16, default="")  # .mp4, .mov, etc.
	
	# Upload tracking
	chunk_size = models.IntegerField(default=5242880)  # 5MB default chunk size
	uploaded_chunks = models.IntegerField(default=0)
	total_chunks = models.IntegerField(default=0)
	bytes_uploaded = models.BigIntegerField(default=0)
	
	# File paths
	temp_file_path = models.CharField(max_length=4096, default="")  # Temporary location during upload
	final_file_path = models.CharField(max_length=4096, default="")  # Final location after completion
	
	# Status and metadata
	status = models.CharField(max_length=32, choices=Status.choices, default=Status.INITIATED, db_index=True)
	metadata = models.JSONField(default=dict, blank=True)  # Store additional metadata
	
	# Timestamps
	created_at = models.DateTimeField(auto_now_add=True, db_index=True)
	updated_at = models.DateTimeField(auto_now=True)
	completed_at = models.DateTimeField(null=True, blank=True)
	
	# Validation
	is_validated = models.BooleanField(default=False)
	validation_error = models.TextField(blank=True, null=True)