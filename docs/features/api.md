# API Endpoints

The PollyDub API only supports GET, OPTION, HEAD methods. All API calls are read-only. 

Authentication is by API Key enabled per-user. Admin/Staff accounts can access all API data for downstream migrations.

Path: /api/{app}

## Apps

### Media

List: /api/media/

Detail: /api/media/{uuid}

### Transcriptions

List: /api/transcriptions/

Detail: /api/transcription/{uuid}

### Translations

List: /api/translations/

Detail: /api/translation/{uuid}

### Encodes

List: /api/encodes/

Detail: /api/encode/{uuid}

### Dubs

List: /api/dubs/

Detail: /api/dub/{uuid}

### Uploads

List: /api/uploads/

Detail: /api/upload/{uuid}

### Languages

List: /api/languages/