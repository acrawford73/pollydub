"""
Bulk transcription from recursive folders

Goal: To transcribe all media files in the folder paths.

# 1. Get all media files from folder paths (recursively), save to path list to DB with status=PENDING
# 2. Transcribe a batch of 4 media files in parallel, status=TRANSCRIBING
# 3. When each media file is transcribed, status=COMPLETE
# 4. Continue transcribing the next batch of 4 media files in parallel, until all PENDING media files are transcribed
# 5. If any failed, set status=FAILED and continue transcribing next in batch, until all FAILED media files are transcribed
"""
