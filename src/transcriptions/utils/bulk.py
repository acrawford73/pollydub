# Bulk transcription from recursive folders

# 1. Get all media files from recursive folder paths, save to DB with status=PENDING
# 2. Transcribe a batch of 4 media files in parallel, status=TRANSCRIBING
# 3. When each media file is transcribed, status=COMPLETE
# 4. Continue transcribing the next batch of 4 media files in parallel, until all PENDING media files are transcribed
# 5. If any failed, set status=FAILED and continue transcribing the next batch of 4 media files in parallel

