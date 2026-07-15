# Digital Ocean Spaces

DO Spaces is an S3 compatible object store / CDN for all static and media files for the platform.

The user files that are stored in remote storage are files that are downloadable from the platform, such as the original media video or audio, the dubbed audio preview, and the encoded video files. This is to offload user-produced files from the server onto long-term storage, until the user deletes the media content from their account.

Transcription and translation data is not stored in remote storage; this is kept in the database only.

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