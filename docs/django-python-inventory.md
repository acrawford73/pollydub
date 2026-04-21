# Django Python inventory

Auto-generated inventory of module-level `class`, `def`, and `async def` in each Django app under `src/`, plus the `pollydub` project package. Methods and nested definitions are omitted. `**/migrations/**` paths are excluded.

Regenerate:

```
python scripts/generate_django_python_inventory.py
```

## apis

### __init__.py
*(no top-level classes or functions)*

### admin.py
*(no top-level classes or functions)*

### apps.py
- `class ApisConfig` — line 4

### authentication.py
- `class APIKeyAuthentication` — line 11

### filters.py
*(no top-level classes or functions)*

### models.py
*(no top-level classes or functions)*

### permissions.py
- `class IsReadOnly` — line 4
- `class IsAdminUserForObject` — line 13
- `class AuthorModifyOrReadOnly` — line 18

### serializers.py
- `class ChunkedUploadSerializerList` — line 19
- `class ChunkedUploadSerializerDetail` — line 27
- `class ChunkedUploadSerializerStatus` — line 34
- `class TranscriptionSerializerList` — line 42
- `class TranscriptionSerializerNested` — line 51
- `class TranscriptionSegmentSerializerList` — line 59
- `class TranscriptionSerializerDetail` — line 66
- `class TranscriptionSerializerStatus` — line 76
- `class TranslationSerializerList` — line 85
- `class TranslationSerializerNested` — line 94
- `class TranslationSegmentSerializerList` — line 102
- `class TranslationSerializerDetail` — line 109
- `class TranslationSerializerStatus` — line 119
- `class EncodeSerializerList` — line 128
- `class EncodeSerializerNested` — line 137
- `class EncodeSerializerDetail` — line 144
- `class EncodeSerializerStatus` — line 154
- `class DubSerializerList` — line 163
- `class DubSerializerNested` — line 172
- `class DubSerializerDetail` — line 179
- `class DubSerializerStatus` — line 186
- `class MediaSerializerList` — line 195
- `class MediaSerializerDetail` — line 204
- `class MediaSerializerStatus` — line 218
- `class MediaFormatSerializerList` — line 225
- `class LanguageSerializerList` — line 234

### tests.py
*(no top-level classes or functions)*

### throttling.py
- `class AnonSustainedThrottle` — line 3
- `class AnonBurstThrottle` — line 6
- `class UserSustainedThrottle` — line 9
- `class UserBurstThrottle` — line 12

### urls.py
*(no top-level classes or functions)*

### views.py
- `class ChunkedUploadListAPI` — line 35
- `class ChunkedUploadDetailAPI` — line 47
- `class ChunkedUploadStatusAPI` — line 62
- `class MediaListAPI` — line 79
- `class MediaDetailAPI` — line 92
- `class MediaStatusAPI` — line 107
- `class MediaFormatAPI` — line 122
- `class TranscriptionListAPI` — line 134
- `class TranscriptionDetailAPI` — line 146
- `class TranscriptionStatusAPI` — line 161
- `class TranslationListAPI` — line 178
- `class TranslationDetailAPI` — line 190
- `class TranslationStatusAPI` — line 205
- `class DubListAPI` — line 222
- `class DubDetailAPI` — line 234
- `class DubStatusAPI` — line 249
- `class EncodeListAPI` — line 266
- `class EncodeDetailAPI` — line 278
- `class EncodeStatusAPI` — line 293
- `class LanguageListAPI` — line 310

## core

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class LoggerConfigAdmin` — line 7

### apps.py
- `class CoreConfig` — line 4

### middleware.py
- `class DynamicLogLevelMiddleware` — line 4

### models.py
- `class LoggerConfig` — line 4

### signals.py
- `def rebuild_cache` — line 13
- `def update_logger_on_save` — line 42
- `def update_logger_on_delete` — line 47

### tasks.py
- `class BaseTaskWithRetry` — line 10
- `def clear_sessions` — line 18

### templatetags/__init__.py
*(no top-level classes or functions)*

### templatetags/core_filters.py
- `def row` — line 13
- `def endrow` — line 18
- `def col` — line 23
- `def endcol` — line 28
- `def duration_format` — line 33
- `def srt_timestamp_format` — line 68
- `def div` — line 82
- `def mul` — line 96
- `def sub` — line 110

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### utils.py
- `def rebuild_cache_from_db` — line 34
- `def apply_cached_log_levels` — line 62

### views.py
- `class Terms` — line 12
- `class Privacy` — line 21
- `class License` — line 30
- `class Help` — line 39
- `class Guidelines` — line 48
- `class FAQ` — line 57
- `class Pricing` — line 66
- `class Robots` — line 76
- `class Security` — line 81

## custom_auth

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class SessionAdmin` — line 17
- `class CustomUserAdmin` — line 28

### apps.py
- `class CustomAuthConfig` — line 4

### forms.py
- `class CustomRegistrationForm` — line 9
- `class CustomAuthenticationForm` — line 26

### models.py
- `class CustomUserManager` — line 11
- `class User` — line 39
- `class UserProfile` — line 56

### owner.py
- `class OwnerListView` — line 6
- `class OwnerDetailView` — line 19
- `class OwnerCreateView` — line 31
- `class OwnerUpdateView` — line 46
- `class OwnerDeleteView` — line 62
- `class OwnerTemplateView` — line 77
- `class OwnerFormView` — line 86
- `class OwnerView` — line 95

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### views.py
- `class CustomPasswordResetView` — line 34
- `class CustomPasswordResetConfirmView` — line 60
- `class CustomPasswordResetDoneView` — line 70
- `class CustomRegistrationView` — line 83
- `class CustomLoginView` — line 95
- `def profile` — line 105
- `def api_access_request` — line 124
- `def api_access_revoke` — line 139
- `def api_access_done` — line 151
- `def password_change` — line 162
- `def password_change_done` — line 167

## dictionaries

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class DictionaryAdmin` — line 8
- `class DictionaryUserAdmin` — line 17
- `class InterjectionAdmin` — line 26
- `class NoBreakAfterAdmin` — line 35

### apps.py
- `class DictionariesConfig` — line 4

### models.py
- `class Dictionary` — line 11
- `class DictionaryUser` — line 28
- `class Interjection` — line 43
- `class NoBreakAfter` — line 52

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### views.py
- `def _initial_language_english` — line 20
- `class DictionaryListView` — line 27
- `class DictionaryDetailView` — line 44
- `class DictionaryCreateView` — line 60
- `class DictionaryUpdateView` — line 79
- `class DictionaryDeleteView` — line 94
- `class DictionaryUserListView` — line 110
- `class DictionaryUserDetailView` — line 127
- `class DictionaryUserCreateView` — line 143
- `class DictionaryUserUpdateView` — line 162
- `class DictionaryUserDeleteView` — line 177

## downloads

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class DownloadAdmin` — line 6
- `class PlatformAdmin` — line 15

### apps.py
- `class DownloadsConfig` — line 4

### forms.py
- `class DownloadForm` — line 9

### models.py
- `def media_path` — line 19
- `class Download` — line 24
- `class DownloadPlatform` — line 88

### tasks.py
- `def _progress_hook_factory` — line 31
- `def _download_media_ytdlp` — line 65
- `def download_task_ytdlp` — line 137

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### utils.py
- `def determine_platform` — line 9

### views.py
- `class DownloadView` — line 19
- `class DownloadStatusJSONView` — line 45

## dubs

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class DubAdmin` — line 6
- `class VoiceAdmin` — line 18

### apps.py
- `class DubsConfig` — line 4

### forms.py
- `class DubForm` — line 5

### models.py
- `def dub_path` — line 21
- `class Dub` — line 26
- `class Voice` — line 75

### tasks.py
*(no top-level classes or functions)*

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### utils/__init__.py
*(no top-level classes or functions)*

### utils/ffmpeg.py
*(no top-level classes or functions)*

### views.py
- `class DubQueueView` — line 37
- `class DubTriggerProcessView` — line 70
- `class DubListView` — line 81
- `class DubDetailView` — line 98
- `class DubUpdateView` — line 114
- `class DubDeleteView` — line 129

## encodes

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class EncodeAdmin` — line 6
- `class EncodeProfileAdmin` — line 18
- `class CaptionTypeAdmin` — line 28
- `class STTModeAdmin` — line 36

### apps.py
- `class EncodesConfig` — line 4

### forms.py
- `class EncodeSelectTranscriptionForm` — line 8
- `class EncodeSelectTranslationForm` — line 22

### models.py
- `class EncodeProfile` — line 28
- `def encode_path` — line 56
- `class Encode` — line 61
- `class CaptionType` — line 121
- `class STTMode` — line 130

### tasks.py
- `def create_srt_file` — line 32
- `def cleanup_encode_file` — line 46
- `class BaseTaskWithRetry` — line 58
- `def encode_caption_task` — line 67
- `def calculate_checksum_task` — line 260

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### utils/__init__.py
*(no top-level classes or functions)*

### utils/ffmpeg.py
- `def burn_srt_into_video` — line 19
- `def insert_srt_into_video` — line 89
- `def insert_multi_srt_into_video` — line 150

### views.py
- `class EncodeQueueTranscriptionCaptionsView` — line 37
- `class EncodeQueueTranscriptionSubtitlesView` — line 49
- `class EncodeQueueTranslationCaptionsView` — line 60
- `class EncodeQueueTranslationSubtitlesView` — line 72
- `class EncodeQueueTranslationSubtitlesMultiView` — line 83
- `class EncodeListView` — line 99
- `class EncodeDetailView` — line 115
- `class EncodeDeleteView` — line 129
- `class EncodeTaskStatusJSONView` — line 141

## files

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class ContentTypeAdmin` — line 8
- `class MediaAdmin` — line 16
- `class MediaStatusAdmin` — line 28
- `class MediaFormatAdmin` — line 35

### apps.py
- `class FilesConfig` — line 4

### management/__init__.py
*(no top-level classes or functions)*

### management/commands/__init__.py
*(no top-level classes or functions)*

### management/commands/purgecdn.py
- `class Command` — line 7

### models.py
- `class ContentType` — line 20
- `def media_path` — line 28
- `def audio_path` — line 32
- `class Media` — line 37
- `class MediaStatus` — line 96
- `class MediaFormat` — line 104

### signals.py
- `def collect_encode_files` — line 11
- `def delete_media_file` — line 28
- `def delete_old_file_on_change` — line 48
- `def delete_replaced_files` — line 70

### tasks.py
- `def update_cache_status` — line 38
- `def extract_audio_task` — line 51
- `def calculate_checksum_task` — line 171

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### utils/__init__.py
*(no top-level classes or functions)*

### utils/ffmpeg.py
- `def run_cmd` — line 12
- `def probe` — line 33
- `def ffprobe_duration` — line 57
- `def extract_audio_segment` — line 76
- `def find_audio_snr` — line 97
- `def extract_audio_to_wav` — line 132
- `def get_video_metadata` — line 157
- `def validate_video_file` — line 229
- `def validate_audio_file` — line 334

### views.py
- `class MediaSelectView` — line 39
- `class MediaListView` — line 45
- `class MediaDetailView` — line 63
- `class MediaUpdateView` — line 84
- `class MediaDeleteView` — line 96
- `class MediaTaskStatusJSONView` — line 108
- `class MediaTriggerProcessView` — line 167

## home

### __init__.py
*(no top-level classes or functions)*

### admin.py
*(no top-level classes or functions)*

### apps.py
- `class CoreConfig` — line 4

### models.py
*(no top-level classes or functions)*

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### views.py
- `class Home` — line 5

## landing

### __init__.py
*(no top-level classes or functions)*

### admin.py
*(no top-level classes or functions)*

### apps.py
- `class LandingConfig` — line 4

### models.py
*(no top-level classes or functions)*

### tests.py
*(no top-level classes or functions)*

### views.py
*(no top-level classes or functions)*

## languages

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class LanguageAdmin` — line 6
- `class FontAdmin` — line 15
- `class FontStyleAdmin` — line 24
- `class FontMapAdmin` — line 32

### apps.py
- `class LanguagesConfig` — line 4

### models.py
- `class FontStyle` — line 7
- `class Font` — line 19
- `class FontMap` — line 33
- `class Language` — line 53

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### views.py
- `class LanguageListView` — line 7

## metrics

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class MetricAdmin` — line 6
- `class MetricTypeAdmin` — line 16
- `class MetricAppAdmin` — line 25

### apps.py
- `class MetricsConfig` — line 4

### models.py
- `class MetricApp` — line 17
- `class MetricType` — line 29
- `class Metric` — line 41

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### views.py
- `class MetricsListView` — line 12

## searches

### __init__.py
*(no top-level classes or functions)*

### admin.py
*(no top-level classes or functions)*

### apps.py
- `class SearchesConfig` — line 4

### models.py
- `class SearchHistory` — line 11

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### views.py
- `class SearchView` — line 17
- `class SearchResultsView` — line 33
- `class SearchHistoryView` — line 227
- `class SearchHistoryClearView` — line 241

## subscriptions

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class SubscriptionPlanAdmin` — line 6
- `class CouponAdmin` — line 10
- `class SubscriptionAdmin` — line 16
- `class CustomDomainAdmin` — line 22

### apps.py
- `class SubscriptionsConfig` — line 4

### models.py
- `class SubscriptionPlan` — line 13
- `class Subscription` — line 24
- `class Coupon` — line 36
- `class CustomDomain` — line 46

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### views.py
- `class SubscriptionSuccessView` — line 15
- `class SubscriptionDetailView` — line 27
- `class SubscriptionCancelView` — line 40
- `class CancelSubscriptionView` — line 52
- `class CreateCheckoutSessionView` — line 63
- `class SubscriptionWebhookView` — line 96
- `class CustomDomainRedirectView` — line 125

## system_status

### __init__.py
*(no top-level classes or functions)*

### admin.py
*(no top-level classes or functions)*

### apps.py
- `class SystemStatusConfig` — line 4

### models.py
*(no top-level classes or functions)*

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### views.py
- `def system_status` — line 8

## transcriptions

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class TranscriptionAdmin` — line 6

### apps.py
- `class TranscriptionsConfig` — line 10

### forms.py
- `class TranscriptionSelectForm` — line 10
- `class TranscriptionForm` — line 24
- `class SegmentForm` — line 33

### models.py
- `class Transcription` — line 21
- `class TranscriptionSegment` — line 70
- `class TranscriptionWord` — line 93

### tasks.py
- `def _mark_transcription_failed` — line 47
- `class BaseTaskWithRetry` — line 67
- `def transcribe_captions_task` — line 75

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### utils/__init__.py
*(no top-level classes or functions)*

### utils/bulk.py
*(no top-level classes or functions)*

### utils/srt_tools.py
- `def format_ts` — line 4
- `def compute_confidence` — line 16
- `def join_words_for_srt` — line 28
- `def chunk_words` — line 51

### utils/whisper_local.py
- `def get_whisper_model` — line 97
- `def detect_language` — line 176
- `def transcribe_to_srt` — line 259

### views.py
- `def seconds_to_hhmmss` — line 42
- `class TranscriptionConfidenceGraphView` — line 50
- `class TranscriptionConfidenceView` — line 89
- `def TranscriptionDownload` — line 109
- `def TranscriptionDownloadText` — line 120
- `def TranscriptionDownloadCSV` — line 141
- `def TranscriptionDownloadWord` — line 156
- `class TranscriptionQueueView` — line 185
- `class TranscriptionListView` — line 196
- `class TranscriptionDetailView` — line 213
- `class TranscriptionTextDetailView` — line 230
- `class TranscriptionUpdateView` — line 247
- `class TranscriptionDeleteView` — line 262
- `class SegmentListView` — line 276
- `class SegmentDetailView` — line 293
- `class SegmentUpdateView` — line 309

## translations

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class TranslationAdmin` — line 7
- `class WhisperModelAdmin` — line 18
- `class TranslationMapAdmin` — line 26
- `class ArgosModelAdmin` — line 34
- `class MarianModelAdmin` — line 42

### apps.py
- `class TranslationsConfig` — line 10

### forms.py
- `class TranslationSelectForm` — line 10
- `class TranslationForm` — line 24
- `class SegmentForm` — line 33

### models.py
- `class Translation` — line 21
- `class TranslationSegment` — line 67
- `class TranslationWord` — line 91
- `class TranslationMap` — line 112
- `class WhisperModel` — line 134
- `class ArgosModel` — line 158
- `class MarianModel` — line 177

### tasks.py
- `def _mark_translation_failed` — line 32
- `class BaseTaskWithRetry` — line 52
- `def translate_captions_task` — line 60
- `def translate_caption_task_foreign` — line 173

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### utils/__init__.py
*(no top-level classes or functions)*

### utils/argos_local.py
- `class ArgosTranslator` — line 7

### utils/marian_local.py
- `def get_marian_model` — line 26
- `def translate_lang_to_lang` — line 49

### utils/redistribute.py
- `def redistribute_text` — line 1

### utils/sentence_grouping.py
- `class SentenceGroup` — line 5
- `def group_segments_into_sentences` — line 25

### utils/translate_local.py
- `def group_segments_into_sentences` — line 8
- `def translate_sentence_groups` — line 51
- `def split_translation_by_duration` — line 61
- `def translate_segments_preserving_timing` — line 100

### utils/translator.py
- `class Translator` — line 1

### utils/whisper_local.py
- `def compute_confidence` — line 32
- `def get_whisper_model` — line 48
- `def translate_to_srt` — line 122

### views.py
- `def seconds_to_hhmmss` — line 41
- `class TranslationConfidenceGraphView` — line 49
- `class TranslationConfidenceView` — line 88
- `def TranslationDownload` — line 108
- `def TranslationDownloadText` — line 119
- `def TranslationDownloadCSV` — line 134
- `def TranslationDownloadWord` — line 149
- `class TranslationQueueView` — line 170
- `class TranslationQueueEnglishView` — line 204
- `class TranslationTriggerView` — line 221
- `class TranslationListView` — line 234
- `class TranslationDetailView` — line 251
- `class TranslationTextDetailView` — line 268
- `class TranslationUpdateView` — line 285
- `class TranslationDeleteView` — line 300
- `class SegmentListView` — line 314
- `class SegmentDetailView` — line 331
- `class SegmentUpdateView` — line 347
- `class SegmentDeleteView` — line 367

## uploads

### __init__.py
*(no top-level classes or functions)*

### admin.py
- `class ChunkedUploadAdmin` — line 6

### apps.py
- `class UploadsConfig` — line 4

### management/__init__.py
*(no top-level classes or functions)*

### management/commands/__init__.py
*(no top-level classes or functions)*

### management/commands/cleanup_incomplete_uploads.py
- `class Command` — line 7

### models.py
- `class ChunkedUpload` — line 13

### signals.py
- `def delete_media_file` — line 12
- `def delete_old_file_on_change` — line 27
- `def delete_replaced_files` — line 48

### tasks.py
- `def cleanup_incomplete_uploads_task` — line 17

### tests.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### views.py
- `class ChunkedUploadPageView` — line 40
- `class ChunkedUploadInitView` — line 75
- `class ChunkedUploadView` — line 179
- `class ChunkedUploadStatusView` — line 322
- `class ChunkedUploadCompleteView` — line 393
- `class ChunkedUploadCancelView` — line 632

## pollydub (project package)

### __init__.py
*(no top-level classes or functions)*

### asgi.py
*(no top-level classes or functions)*

### backends.py
- `class SpacesBaseStorage` — line 6
- `class StaticStorage` — line 36
- `class MediaStorage` — line 48
- `class PrivateMediaStorage` — line 58

### celery.py
- `def setup_dynamic_logging` — line 46
- `def refresh_log_levels_before_task` — line 51

### settings.py
*(no top-level classes or functions)*

### urls.py
*(no top-level classes or functions)*

### wsgi.py
*(no top-level classes or functions)*

## Non-app

### manage.py
- `def main` — line 7
