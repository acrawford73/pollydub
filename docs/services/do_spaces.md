# Digital Ocean Spaces

DO Spaces is an S3 compatible object store / CDN for static files and user-downloadable media on the platform.

## Storage layout

Production uses two Django storage backends:

| Alias | Backend | Purpose |
|---|---|---|
| `default` | Local `FileSystemStorage` at `MEDIA_ROOT` | Pipeline and intermediate files (extracted audio, dub WAVs, Kokoro segments). Tasks access these via `.path` or `local_file_path()`. |
| `media` | `MediaStorage` (DO Spaces) | User-downloadable assets only: original media, dub MP3 preview, encoded video. |
| `staticfiles` | `StaticStorage` (DO Spaces) | CSS, JS, and other static assets. |

FileFields without an explicit `storage=` parameter use `default` (local). FileFields with `storage=storages['media']` are stored on DO Spaces and served via presigned CDN URLs.

Transcription and translation data is not stored in remote storage; this is kept in the database only.

Processing files that were created before this split may still exist on Spaces until the media record is deleted or the item is re-processed.

## Install

Boto3 Pip packages are installed with the `requirements.txt` file.

## Configure

### Bucket

Go to the Spaces Object Storage page.

Create a new bucket by clicking 'Create Bucket'.

Do not use periods '.' in the bucket name! Only hyphens '-' are allowed.

The cost of each bucket is $5/month minimum.

### Access Keys

On the 'Access Keys' tab, click 'Create Access Key'.

Select 'Limited Access'. Select the bucket created in the previous step.

Set the Permissions to 'Read/Write/Delete'.

Give the access key a long name, such as 'pollydub-site-key-1783322864572'. 

Click 'Create Access Key' at the bottom.

### CORS Configuration

[How to Configure Cross-Origin Resource Sharing](https://docs.digitalocean.com/products/spaces/how-to/configure-cors/)

### Enable CDN.

Go to the 'Enable CDN' menu and click Enable.