import uuid

from django.db import models
from django.db.models import Index
from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.postgres.fields import ArrayField

from files.models import Media


class ChunkedUpload(models.Model):
	"""
	Model to track chunked file uploads for large video files.
	Follows OWASP File Upload Cheat Sheet guidelines.
	"""
	class Status(models.TextChoices):
		INITIATED = "Initiated"
		UPLOADING = "Uploading"
		COMPLETED = "Completed"
		CANCELLED = "Cancelled"
		FAILED = "Failed"
	
	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chunked_uploads')
	media = models.ForeignKey(Media, on_delete=models.CASCADE, related_name='uploads')
	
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

	class Meta:
		ordering = ['-created_at']
		indexes = [
			models.Index(fields=['status', '-created_at']),
			models.Index(fields=['owner', 'status']),
			models.Index(fields=['-created_at']),
		]

	def __str__(self):
		return f"{self.file_name} ({self.status}) - {self.owner.email}"

	@property
	def progress_percentage(self):
		"""Calculate upload progress percentage."""
		if self.file_size == 0:
			return 0
		return min(100, int((self.bytes_uploaded / self.file_size) * 100))

	@property
	def is_complete(self):
		"""Check if upload is complete."""
		return self.status == self.Status.COMPLETED and self.bytes_uploaded >= self.file_size
