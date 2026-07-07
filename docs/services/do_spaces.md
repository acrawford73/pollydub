# Digital Ocean Spaces

DO Spaces is an S3 compatible object store / CDN for all static and media files for the platform.

The files that are stored in remote storage are the original media video or audio, audio extraction, dubbed audio, and encoded video files. 

Transcription or translation data are not stored there; just the database.

## Install

Boto3 Pip package is installed with the `requirements.txt` file.

## Configure

### Bucket

Go to the Spaces Object Storage page.

Create a new bucket by clicking 'Create Bucket'.

Do not use '.' periods in the bucket name. Only hyphens '-' are allowed.

Each Bucket costs $5/month.

### Access Keys

On the 'Access Keys' tab, click 'Create Access Key'.

Select 'Limited Access'. Select the bucket created in the previous step.

Set the Permissions to 'Read/Write/Delete'.

Give the access key a long name, such as 'pollydub-site-key-1783322864572'. 

Click 'Create Access Key' at the bottom.

### CORS Configuration

[How to Configure Cross-Origin Resource Sharing](https://docs.digitalocean.com/products/spaces/how-to/configure-cors/)

### Enable CDN.

