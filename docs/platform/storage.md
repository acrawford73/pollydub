# Storage

Media files and the Django website static files are stored on a S3 compatible CDN.

CDN storage is provided to paid users.

Free users will have their media files removed after 72 hours (3 days).

## Installation

Python Pip packages are already listed in the `requirements.txt` file.

## Configuration

The storages configurations are at the project environment `~/pollydub/.env` file. These values will depend on the S3 compatible storage vendor.

For example:

```ini
DO_SPACES_BUCKET=pollydub-bucket-name
DO_SPACES_KEY=
DO_SPACES_SECRET=
DO_SPACES_ENDPOINT_URL=https://pollydub-abc123-1.nyc3.digitaloceanspaces.com
DO_SPACES_CDN_ENDPOINT_URL=https://pollydub-abc123-1.nyc3.cdn.digitaloceanspaces.com
DO_SPACES_REGION=nyc3
DO_API_TOKEN=
CDN_PROVIDER=digitalocean
CDN_CUSTOM_DOMAIN=
CF_ZONE_ID=
CF_API_TOKEN=
``