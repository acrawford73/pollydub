/**
 * Chunked File Upload Handler
 * Supports pause/resume/cancel functionality for large video file uploads
 * Following OWASP File Upload Cheat Sheet guidelines
 */

class ChunkedUploader {
	constructor(options = {}) {
		this.chunkSize = options.chunkSize || 2 * 1024 * 1024; // 2MB default
		this.maxRetries = options.maxRetries || 3;
		this.retryDelay = options.retryDelay || 1000; // 1 second
		this.uploadApi = '/api/chunked-upload/'
		this.initUrl = options.initUrl || this.uploadApi + 'init/';
		this.uploadUrl = options.uploadUrl || this.uploadApi;
		this.statusUrl = options.statusUrl || this.uploadApi;
		this.completeUrl = options.completeUrl || this.uploadApi;
		this.cancelUrl = options.cancelUrl || this.uploadApi;
		// this.initUrl = options.initUrl || '/api/chunked-upload/init/';
		// this.uploadUrl = options.uploadUrl || '/api/chunked-upload/';
		// this.statusUrl = options.statusUrl || '/api/chunked-upload/';
		// this.completeUrl = options.completeUrl || '/api/chunked-upload/';
		// this.cancelUrl = options.cancelUrl || '/api/chunked-upload/';
		
		this.uploadId = null;
		this.file = null;
		this.totalChunks = 0;
		this.uploadedChunks = 0;
		this.paused = false;
		this.cancelled = false;
		this.status = 'idle'; // idle, initializing, uploading, paused, completing, completed, failed, cancelled
		
		this.onProgress = options.onProgress || (() => {});
		this.onStatusChange = options.onStatusChange || (() => {});
		this.onComplete = options.onComplete || (() => {});
		this.onError = options.onError || (() => {});
		this.onCancel = options.onCancel || (() => {});
		
		this.abortController = null;
		this.currentChunkIndex = 0;
	}
	
	/**
	 * Initialize upload session
	 */
	async init(file) {
		if (!file) {
			throw new Error('File is required');
		}
		
		// Validate file extension
		const allowedExtensions = ['.mp4', '.mov', '.qt', '.mkv', '.mp3', '.m4a', '.wav', '.ogg', '.flac'];
		// const allowedVideoExtensionsString = '{{ allowed_video_extensions_str }}';
		// const allowedAudioExtensionsString = '{{ allowed_audio_extensions_str }}';
		// const allowedVideoExtensions = {{ allowed_video_extensions_ext|safe }};
		// const allowedAudioExtensions = {{ allowed_audio_extensions_ext|safe }};
		// const allowedExtensions = [...allowedVideoExtensions, ...allowedAudioExtensions];
		
		const fileExt = '.' + file.name.split('.').pop().toLowerCase();
		if (!allowedExtensions.includes(fileExt)) {
			throw new Error(`File extension ${fileExt} is not allowed. Allowed: MP4, MOV, QT, MKV, MP3, M4A, WAV, OGG, FLAC`);
		//	throw new Error(`File extension ${fileExt} is not allowed. Allowed video: ${allowedVideoExtensionsString.toUpperCase()}. Allowed audio: ${allowedAudioExtensionsString.toUpperCase()}`, 'danger');
		}
		
		// Validate file size (max 2GB)
		const maxSize = 2 * 1024 * 1024 * 1024; // 2GB
		if (file.size > maxSize) {
			throw new Error(`File size exceeds maximum of ${this.formatBytes(maxSize)}`);
		}
		
		this.file = file;
		this.status = 'initializing';
		this.updateStatus();
		
		try {
			const response = await fetch(this.initUrl, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
					'X-CSRFToken': this.getCsrfToken(),
				},
				body: JSON.stringify({
					file_name: file.name,
					file_size: file.size,
					file_type: file.type || '',
					chunk_size: this.chunkSize,
				}),
				credentials: 'include',
			});
			
			if (!response.ok) {
				const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
				throw new Error(errorData.error || `HTTP ${response.status}`);
			}
			
			const data = await response.json();
			this.uploadId = data.upload_id;
			this.totalChunks = data.total_chunks;
			this.chunkSize = data.chunk_size;
			
			this.status = 'idle';
			this.updateStatus();
			
			return data;
		} catch (error) {
			this.status = 'failed';
			this.updateStatus();
			this.onError(error);
			throw error;
		}
	}
	
	/**
	 * Start or resume upload
	 */
	async start() {
		if (!this.uploadId) {
			throw new Error('Upload not initialized. Call init() first.');
		}
		
		if (this.status === 'completed') {
			throw new Error('Upload already completed');
		}
		
		if (this.status === 'cancelled') {
			throw new Error('Upload was cancelled');
		}
		
		// Check status to resume from correct position
		await this.checkStatus();
		
		this.paused = false;
		this.cancelled = false;
		this.status = 'uploading';
		this.updateStatus();
		
		// Start uploading chunks
		await this.uploadChunks();
	}
	
	/**
	 * Pause upload
	 */
	pause() {
		this.paused = true;
		this.status = 'paused';
		this.updateStatus();
		
		if (this.abortController) {
			this.abortController.abort();
		}
	}
	
	/**
	 * Cancel upload
	 */
	async cancel() {
		this.cancelled = true;
		this.paused = false;
		
		if (this.abortController) {
			this.abortController.abort();
		}
		
		if (this.uploadId) {
			try {
				const response = await fetch(`${this.cancelUrl}${this.uploadId}/cancel/`, {
					method: 'POST',
					headers: {
						'X-CSRFToken': this.getCsrfToken(),
					},
					credentials: 'include',
				});
				
				if (response.ok) {
					this.status = 'cancelled';
					this.updateStatus();
					this.onCancel();
				}
			} catch (error) {
				console.error('Error cancelling upload:', error);
			}
		}
		
		this.reset();
	}
	
	/**
	 * Check upload status (for resume)
	 */
	async checkStatus() {
		if (!this.uploadId) {
			return;
		}
		
		try {
			const response = await fetch(`${this.statusUrl}${this.uploadId}/status/`, {
				method: 'GET',
				headers: {
					'X-CSRFToken': this.getCsrfToken(),
				},
				credentials: 'include',
			});
			
			if (response.ok) {
				const data = await response.json();
				this.uploadedChunks = data.uploaded_chunks || 0;
				this.currentChunkIndex = this.uploadedChunks;
				
				// Calculate progress
				const progress = data.progress || 0;
				this.onProgress({
					bytesUploaded: data.bytes_uploaded || 0,
					totalBytes: data.file_size || 0,
					progress: progress,
					chunksUploaded: this.uploadedChunks,
					totalChunks: data.total_chunks || 0,
				});
				
				return data;
			}
		} catch (error) {
			console.error('Error checking status:', error);
		}
	}
	
	/**
	 * Upload all chunks
	 */
	async uploadChunks() {
		while (this.currentChunkIndex < this.totalChunks && !this.paused && !this.cancelled) {
			await this.uploadChunk(this.currentChunkIndex);
			
			if (!this.paused && !this.cancelled) {
				this.currentChunkIndex++;
			}
		}
		
		// If upload completed, finish it
		if (this.currentChunkIndex >= this.totalChunks && !this.paused && !this.cancelled) {
			await this.complete();
		}
	}
	
	/**
	 * Upload a single chunk
	 */
	async uploadChunk(chunkIndex, retryCount = 0) {
		if (this.paused || this.cancelled) {
			return;
		}
		
		const start = chunkIndex * this.chunkSize;
		const end = Math.min(start + this.chunkSize, this.file.size);
		const chunk = this.file.slice(start, end);
		
		this.abortController = new AbortController();
		
		const formData = new FormData();
		formData.append('chunk', chunk);
		formData.append('chunk_number', chunkIndex.toString());
		
		try {
			const response = await fetch(`${this.uploadUrl}${this.uploadId}/chunk/`, {
				method: 'POST',
				headers: {
					'X-CSRFToken': this.getCsrfToken(),
				},
				body: formData,
				signal: this.abortController.signal,
				credentials: 'include',
			});
			
			if (!response.ok) {
				const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
				throw new Error(errorData.error || `HTTP ${response.status}`);
			}
			
			const data = await response.json();
			
			// Update progress
			this.uploadedChunks = Math.max(this.uploadedChunks, chunkIndex + 1);
			
			this.onProgress({
				bytesUploaded: data.bytes_uploaded || 0,
				totalBytes: this.file.size,
				progress: data.progress || 0,
				chunksUploaded: this.uploadedChunks,
				totalChunks: this.totalChunks,
			});
			
			return data;
		} catch (error) {
			if (error.name === 'AbortError') {
				// Upload was paused or cancelled
				return;
			}
			
			// Retry on error
			if (retryCount < this.maxRetries) {
				await this.delay(this.retryDelay * (retryCount + 1));
				return this.uploadChunk(chunkIndex, retryCount + 1);
			} else {
				this.status = 'failed';
				this.updateStatus();
				this.onError(error);
				throw error;
			}
		}
	}
	
	/**
	 * Complete the upload
	 */
	async complete() {
		if (!this.uploadId) {
			throw new Error('Upload not initialized');
		}
		
		const completeUrl = `${this.completeUrl}${this.uploadId}/complete/`;
		//console.log('ChunkedUploader.complete() called:', { uploadId: this.uploadId, completeUrl });
		
		this.status = 'completing';
		this.updateStatus();
		
		try {
			//console.log('Sending POST request to:', completeUrl);
			const response = await fetch(completeUrl, {
				method: 'POST',
				headers: {
					'X-CSRFToken': this.getCsrfToken(),
				},
				credentials: 'include',
			});
			
			//console.log('Response received:', { status: response.status, statusText: response.statusText, ok: response.ok });
			
			if (!response.ok) {
				const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
				console.error('Complete request failed:', errorData);
				throw new Error(errorData.error || `HTTP ${response.status}`);
			}
			
			const data = await response.json();
			//console.log('Complete request successful:', data);
			
			this.status = 'completed';
			this.updateStatus();
			this.onComplete(data);
			
			return data;
		} catch (error) {
			console.error('Error in complete():', error);
			this.status = 'failed';
			this.updateStatus();
			this.onError(error);
			throw error;
		}
	}
	
	/**
	 * Reset uploader state
	 */
	reset() {
		this.uploadId = null;
		this.file = null;
		this.totalChunks = 0;
		this.uploadedChunks = 0;
		this.currentChunkIndex = 0;
		this.paused = false;
		this.cancelled = false;
		this.status = 'idle';
		this.abortController = null;
		this.updateStatus();
	}
	
	/**
	 * Get CSRF token from cookies
	 */
	getCsrfToken() {
		const meta = document.querySelector('meta[name="csrf-token"]');
		if (meta && meta.content) {
			return meta.content;
		}
		const input = document.querySelector('[name=csrfmiddlewaretoken]');
		if (input && input.value) {
			return input.value;
		}
		const name = 'csrftoken';
		let cookieValue = null;
		if (document.cookie && document.cookie !== '') {
			const cookies = document.cookie.split(';');
			for (let i = 0; i < cookies.length; i++) {
				const cookie = cookies[i].trim();
				if (cookie.substring(0, name.length + 1) === (name + '=')) {
					cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
					break;
				}
			}
		}
		return cookieValue || '';
	}
	
	/**
	 * Update status and trigger callback
	 */
	updateStatus() {
		this.onStatusChange(this.status);
	}
	
	/**
	 * Utility: Delay
	 */
	delay(ms) {
		return new Promise(resolve => setTimeout(resolve, ms));
	}
	
	/**
	 * Utility: Format bytes
	 */
	formatBytes(bytes, decimals = 2) {
		if (bytes === 0) return '0 Bytes';
		const k = 1024;
		const dm = decimals < 0 ? 0 : decimals;
		const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
		const i = Math.floor(Math.log(bytes) / Math.log(k));
		return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
	}
}

// Make it available globally
if (typeof window !== 'undefined') {
	window.ChunkedUploader = ChunkedUploader;
}
