# Django Python inventory

Auto-generated inventory of the full source line of each module-level `class`, `def`, and `async def` in each Django app under `src/`, plus the `pollydub` project package. Methods and nested definitions are omitted. `**/migrations/**` paths are excluded. Files with no top-level classes or functions are omitted.

Regenerate:

```
python scripts/generate_django_python_inventory.py
```

## apis

### apps.py
- `class ApisConfig(AppConfig):`

### authentication.py
- `class APIKeyAuthentication(authentication.BaseAuthentication):`

### permissions.py
- `class IsReadOnly(permissions.BasePermission):`
- `class IsAdminUserForObject(permissions.IsAdminUser):`
- `class AuthorModifyOrReadOnly(permissions.IsAuthenticatedOrReadOnly):`

### serializers.py
- `class ChunkedUploadSerializerList(serializers.ModelSerializer):`
- `class ChunkedUploadSerializerDetail(serializers.ModelSerializer):`
- `class ChunkedUploadSerializerStatus(serializers.ModelSerializer):`
- `class TranscriptionSerializerList(serializers.ModelSerializer):`
- `class TranscriptionSerializerNested(serializers.ModelSerializer):`
- `class TranscriptionSegmentSerializerList(serializers.ModelSerializer):`
- `class TranscriptionSerializerDetail(serializers.ModelSerializer):`
- `class TranscriptionSerializerStatus(serializers.ModelSerializer):`
- `class TranslationSerializerList(serializers.ModelSerializer):`
- `class TranslationSerializerNested(serializers.ModelSerializer):`
- `class TranslationSegmentSerializerList(serializers.ModelSerializer):`
- `class TranslationSerializerDetail(serializers.ModelSerializer):`
- `class TranslationSerializerStatus(serializers.ModelSerializer):`
- `class EncodeSerializerList(serializers.ModelSerializer):`
- `class EncodeSerializerNested(serializers.ModelSerializer):`
- `class EncodeSerializerDetail(serializers.ModelSerializer):`
- `class EncodeSerializerStatus(serializers.ModelSerializer):`
- `class DubSerializerList(serializers.ModelSerializer):`
- `class DubSerializerNested(serializers.ModelSerializer):`
- `class DubSerializerDetail(serializers.ModelSerializer):`
- `class DubSerializerStatus(serializers.ModelSerializer):`
- `class MediaSerializerList(serializers.ModelSerializer):`
- `class MediaSerializerDetail(serializers.ModelSerializer):`
- `class MediaSerializerStatus(serializers.ModelSerializer):`
- `class MediaFormatSerializerList(serializers.ModelSerializer):`
- `class LanguageSerializerList(serializers.ModelSerializer):`

### throttling.py
- `class AnonSustainedThrottle(AnonRateThrottle):`
- `class AnonBurstThrottle(AnonRateThrottle):`
- `class UserSustainedThrottle(UserRateThrottle):`
- `class UserBurstThrottle(UserRateThrottle):`

### views.py
- `class ChunkedUploadListAPI(generics.ListAPIView):`
- `class ChunkedUploadDetailAPI(generics.RetrieveAPIView):`
- `class ChunkedUploadStatusAPI(generics.RetrieveAPIView):`
- `class MediaListAPI(generics.ListAPIView):`
- `class MediaDetailAPI(generics.RetrieveAPIView):`
- `class MediaStatusAPI(generics.RetrieveAPIView):`
- `class MediaFormatAPI(generics.ListAPIView):`
- `class TranscriptionListAPI(generics.ListAPIView):`
- `class TranscriptionDetailAPI(generics.RetrieveAPIView):`
- `class TranscriptionStatusAPI(generics.RetrieveAPIView):`
- `class TranslationListAPI(generics.ListAPIView):`
- `class TranslationDetailAPI(generics.RetrieveAPIView):`
- `class TranslationStatusAPI(generics.RetrieveAPIView):`
- `class DubListAPI(generics.ListAPIView):`
- `class DubDetailAPI(generics.RetrieveAPIView):`
- `class DubStatusAPI(generics.RetrieveAPIView):`
- `class EncodeListAPI(generics.ListAPIView):`
- `class EncodeDetailAPI(generics.RetrieveAPIView):`
- `class EncodeStatusAPI(generics.RetrieveAPIView):`
- `class LanguageListAPI(generics.ListAPIView):`

## core

### admin.py
- `class LoggerConfigAdmin(admin.ModelAdmin):`

### apps.py
- `class CoreConfig(AppConfig):`

### middleware.py
- `class DynamicLogLevelMiddleware:`

### models.py
- `class LoggerConfig(models.Model):`

### signals.py
- `def rebuild_cache():`
- `def update_logger_on_save(sender, instance, **kwargs):`
- `def update_logger_on_delete(sender, **kwargs):`

### tasks.py
- `class BaseTaskWithRetry(Task):`
- `def clear_sessions(self):`

### templatetags/core_filters.py
- `def row(extra_classes=""):`
- `def endrow():`
- `def col(extra_classes=""):`
- `def endcol():`
- `def duration_format(value):`
- `def srt_timestamp_format(value):`
- `def div(value, arg):`
- `def mul(value, arg):`
- `def sub(value, arg):`

### utils.py
- `def rebuild_cache_from_db():`
- `def apply_cached_log_levels():`

### views.py
- `class Terms(TemplateView):`
- `class Privacy(TemplateView):`
- `class License(TemplateView):`
- `class Help(LoginRequiredMixin, TemplateView):`
- `class Guidelines(TemplateView):`
- `class FAQ(TemplateView):`
- `class Pricing(TemplateView):`
- `class Robots(TemplateView):`
- `class Security(TemplateView):`

## custom_auth

### admin.py
- `class SessionAdmin(admin.ModelAdmin):`
- `class CustomUserAdmin(UserAdmin):`

### apps.py
- `class CustomAuthConfig(AppConfig):`

### forms.py
- `class CustomRegistrationForm(RegistrationForm):`
- `class CustomAuthenticationForm(AuthenticationForm):`

### models.py
- `class CustomUserManager(UserManager):`
- `class User(AbstractUser):`
- `class UserProfile(models.Model):`

### owner.py
- `class OwnerListView(LoginRequiredMixin, ListView):`
- `class OwnerDetailView(LoginRequiredMixin, DetailView):`
- `class OwnerCreateView(LoginRequiredMixin, CreateView):`
- `class OwnerUpdateView(LoginRequiredMixin, UpdateView):`
- `class OwnerDeleteView(LoginRequiredMixin, DeleteView):`
- `class OwnerTemplateView(LoginRequiredMixin, TemplateView):`
- `class OwnerFormView(LoginRequiredMixin, FormView):`
- `class OwnerView(LoginRequiredMixin, View):`

### views.py
- `class CustomPasswordResetView(FormView):`
- `class CustomPasswordResetConfirmView(PasswordResetConfirmView):`
- `class CustomPasswordResetDoneView(PasswordResetDoneView):`
- `class CustomRegistrationView(RegistrationView):`
- `class CustomLoginView(LoginView):`
- `def profile(request):`
- `def api_access_request(request):`
- `def api_access_revoke(request):`
- `def api_access_done(request):`
- `def password_change(request):`
- `def password_change_done(request):`

## dictionaries

### admin.py
- `class DictionaryAdmin(admin.ModelAdmin):`
- `class DictionaryUserAdmin(admin.ModelAdmin):`
- `class InterjectionAdmin(admin.ModelAdmin):`
- `class NoBreakAfterAdmin(admin.ModelAdmin):`

### apps.py
- `class DictionariesConfig(AppConfig):`

### models.py
- `class Dictionary(models.Model):`
- `class DictionaryUser(models.Model):`
- `class Interjection(models.Model):`
- `class NoBreakAfter(models.Model):`

### views.py
- `def _initial_language_english():`
- `class DictionaryListView(LoginRequiredMixin, ListView):`
- `class DictionaryDetailView(LoginRequiredMixin, DetailView):`
- `class DictionaryCreateView(LoginRequiredMixin, CreateView):`
- `class DictionaryUpdateView(LoginRequiredMixin, UpdateView):`
- `class DictionaryDeleteView(LoginRequiredMixin, DeleteView):`
- `class DictionaryUserListView(OwnerListView):`
- `class DictionaryUserDetailView(OwnerDetailView):`
- `class DictionaryUserCreateView(OwnerCreateView):`
- `class DictionaryUserUpdateView(OwnerUpdateView):`
- `class DictionaryUserDeleteView(OwnerDeleteView):`

## downloads

### admin.py
- `class DownloadAdmin(admin.ModelAdmin):`
- `class PlatformAdmin(admin.ModelAdmin):`

### apps.py
- `class DownloadsConfig(AppConfig):`

### forms.py
- `class DownloadForm(forms.ModelForm):`

### models.py
- `def media_path(instance, filename):`
- `class Download(models.Model):`
- `class DownloadPlatform(models.Model):`

### tasks.py
- `def _progress_hook_factory(download_id, download_obj):`
- `def _download_media_ytdlp(self, download_id, download_url, user_id, temp_dir):`
- `def download_task_ytdlp(self, download_id, user_id):`

### utils.py
- `def determine_platform(download_url):`

### views.py
- `class DownloadView(LoginRequiredMixin, View):`
- `class DownloadStatusJSONView(LoginRequiredMixin, View):`

## dubs

### admin.py
- `class DubAdmin(admin.ModelAdmin):`
- `class VoiceAdmin(admin.ModelAdmin):`

### apps.py
- `class DubsConfig(AppConfig):`

### forms.py
- `class DubForm(forms.ModelForm):`

### models.py
- `def dub_path(instance, filename):`
- `class Dub(models.Model):`
- `class Voice(models.Model):`

### views.py
- `class DubQueueView(OwnerFormView):`
- `class DubTriggerProcessView(LoginRequiredMixin, View):`
- `class DubListView(OwnerListView):`
- `class DubDetailView(OwnerDetailView):`
- `class DubUpdateView(OwnerUpdateView):`
- `class DubDeleteView(OwnerDeleteView):`

## encodes

### admin.py
- `class EncodeAdmin(admin.ModelAdmin):`
- `class EncodeProfileAdmin(admin.ModelAdmin):`
- `class SubtitleTypeAdmin(admin.ModelAdmin):`
- `class STTModeAdmin(admin.ModelAdmin):`

### apps.py
- `class EncodesConfig(AppConfig):`

### forms.py
- `class EncodeSelectTranscriptionForm(forms.Form):`
- `class EncodeSelectTranslationForm(forms.Form):`

### models.py
- `class EncodeProfile(models.Model):`
- `def encode_path(instance, filename):`
- `class Encode(models.Model):`
- `class SubtitleType(models.Model):`
- `class STTMode(models.Model):`

### tasks.py
- `def create_srt_file(segments, file_path):`
- `def cleanup_encode_file(path, media_id, user_id, context="cleanup"):`
- `class BaseTaskWithRetry(Task):`
- `def encode_caption_task(self, media_id, stt_type, subtitle_type, multi):`
- `def calculate_checksum_task(self, encode_id):`

### utils/ffmpeg.py
- `def burn_srt_into_video(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_font):`
- `def insert_srt_into_video(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_name_native):`
- `def insert_multi_srt_into_video(media_id, user_id, src_media_path, encode_path, subtitle_inputs):`

### views.py
- `class EncodeQueueTranscriptionCaptionsView(LoginRequiredMixin, View):`
- `class EncodeQueueTranscriptionSubtitlesView(LoginRequiredMixin, View):`
- `class EncodeQueueTranslationCaptionsView(LoginRequiredMixin, View):`
- `class EncodeQueueTranslationSubtitlesView(LoginRequiredMixin, View):`
- `class EncodeQueueTranslationSubtitlesMultiView(LoginRequiredMixin, View):`
- `class EncodeListView(OwnerListView):`
- `class EncodeDetailView(OwnerDetailView):`
- `class EncodeDeleteView(OwnerDeleteView):`
- `class EncodeTaskStatusJSONView(LoginRequiredMixin, View):`

## files

### admin.py
- `class ContentTypeAdmin(admin.ModelAdmin):`
- `class MediaAdmin(admin.ModelAdmin):`
- `class MediaStatusAdmin(admin.ModelAdmin):`
- `class MediaFormatAdmin(admin.ModelAdmin):`

### apps.py
- `class FilesConfig(AppConfig):`

### management/commands/purgecdn.py
- `class Command(BaseCommand):`

### models.py
- `class ContentType(models.Model):`
- `def media_path(instance, filename):`
- `def audio_path(instance, filename):`
- `class Media(models.Model):`
- `class MediaStatus(models.Model):`
- `class MediaFormat(models.Model):`

### signals.py
- `def collect_encode_files(sender, instance, **kwargs):`
- `def delete_media_file(sender, instance, **kwargs):`
- `def delete_old_file_on_change(sender, instance, **kwargs):`
- `def delete_replaced_files(sender, instance, **kwargs):`

### tasks.py
- `def update_cache_status(media_id, status, progress, user_id):`
- `def extract_audio_task(self, media_id, user_id):`
- `def calculate_checksum_task(self, media_id):`

### utils/ffmpeg.py
- `def run_cmd(cmd, env=None):`
- `def probe(path):`
- `def ffprobe_duration(media_file: Path, media_id: str) -> float:`
- `def extract_audio_segment(src_path, out_path, duration):`
- `def find_audio_snr(src_path, media_id, user_id):`
- `def extract_audio_to_wav(src_path, out_path, media_id, user_id): #, audio_snr):`
- `def get_video_metadata(file_path):`
- `def validate_video_file(file_path):`
- `def validate_audio_file(file_path):`

### views.py
- `class MediaSelectView(LoginRequiredMixin, View):`
- `class MediaListView(OwnerListView):`
- `class MediaDetailView(OwnerDetailView):`
- `class MediaUpdateView(OwnerUpdateView):`
- `class MediaDeleteView(OwnerDeleteView):`
- `class MediaTaskStatusJSONView(LoginRequiredMixin, View):`
- `class MediaTriggerProcessView(LoginRequiredMixin, View):`

## home

### apps.py
- `class CoreConfig(AppConfig):`

### views.py
- `class Home(TemplateView):`

## landing

### apps.py
- `class LandingConfig(AppConfig):`

## languages

### admin.py
- `class LanguageAdmin(admin.ModelAdmin):`
- `class FontAdmin(admin.ModelAdmin):`
- `class FontStyleAdmin(admin.ModelAdmin):`
- `class FontMapAdmin(admin.ModelAdmin):`

### apps.py
- `class LanguagesConfig(AppConfig):`

### models.py
- `class FontStyle(models.Model):`
- `class Font(models.Model):`
- `class FontMap(models.Model):`
- `class Language(models.Model):`

### views.py
- `class LanguageListView(LoginRequiredMixin, ListView):`

## metrics

### admin.py
- `class MetricAdmin(admin.ModelAdmin):`
- `class MetricTypeAdmin(admin.ModelAdmin):`
- `class MetricAppAdmin(admin.ModelAdmin):`

### apps.py
- `class MetricsConfig(AppConfig):`

### models.py
- `class MetricApp(models.Model):`
- `class MetricType(models.Model):`
- `class Metric(models.Model):`

### views.py
- `class MetricsListView(OwnerListView):`

## searches

### apps.py
- `class SearchesConfig(AppConfig):`

### models.py
- `class SearchHistory(models.Model):`

### views.py
- `class SearchView(OwnerTemplateView):`
- `class SearchResultsView(OwnerTemplateView):`
- `class SearchHistoryView(OwnerListView):`
- `class SearchHistoryClearView(OwnerView):`

## subscriptions

### admin.py
- `class SubscriptionPlanAdmin(admin.ModelAdmin):`
- `class CouponAdmin(admin.ModelAdmin):`
- `class SubscriptionAdmin(admin.ModelAdmin):`
- `class CustomDomainAdmin(admin.ModelAdmin):`

### apps.py
- `class SubscriptionsConfig(AppConfig):`

### models.py
- `class SubscriptionPlan(models.Model):`
- `class Subscription(models.Model):`
- `class Coupon(models.Model):`
- `class CustomDomain(models.Model):`

### views.py
- `class SubscriptionSuccessView(LoginRequiredMixin, View):`
- `class SubscriptionDetailView(LoginRequiredMixin, View):`
- `class SubscriptionCancelView(LoginRequiredMixin, View):`
- `class CancelSubscriptionView(LoginRequiredMixin, View):`
- `class CreateCheckoutSessionView(LoginRequiredMixin, View):`
- `class SubscriptionWebhookView(LoginRequiredMixin, View):`
- `class CustomDomainRedirectView(View):`

## system_status

### apps.py
- `class SystemStatusConfig(AppConfig):`

### views.py
- `def system_status(request):`

## transcriptions

### admin.py
- `class TranscriptionAdmin(admin.ModelAdmin):`

### apps.py
- `class TranscriptionsConfig(AppConfig):`

### forms.py
- `class TranscriptionSelectForm(forms.Form):`
- `class TranscriptionForm(forms.ModelForm):`
- `class SegmentForm(forms.ModelForm):`

### models.py
- `class Transcription(models.Model):`
- `class TranscriptionSegment(models.Model):`
- `class TranscriptionWord(models.Model):`

### tasks.py
- `def _mark_transcription_failed(media, transcription, exc):`
- `class BaseTaskWithRetry(Task):`
- `def transcribe_captions_task(self, media_id, user_id):`

### utils/srt_tools.py
- `def format_ts(t):`
- `def compute_confidence(seg):`
- `def join_words_for_srt(words):`
- `def chunk_words(words, max_chars=42, max_duration=4.5):`

### utils/whisper_local.py
- `def get_whisper_model(model_size, device_type, compute_type):`
- `def detect_language(media_id, user_id, audio_path, max_segments):`
- `def transcribe_to_srt(media_id, user_id, audio_path, language_code):`

### views.py
- `def seconds_to_hhmmss(x, pos):`
- `class TranscriptionConfidenceGraphView(LoginRequiredMixin, View):`
- `class TranscriptionConfidenceView(OwnerDetailView):`
- `def TranscriptionDownload(request, pk):`
- `def TranscriptionDownloadText(request, pk):`
- `def TranscriptionDownloadCSV(request, pk):`
- `def TranscriptionDownloadWord(request, pk):`
- `class TranscriptionQueueView(LoginRequiredMixin, View):`
- `class TranscriptionListView(OwnerListView):`
- `class TranscriptionDetailView(OwnerDetailView):`
- `class TranscriptionTextDetailView(OwnerDetailView):`
- `class TranscriptionUpdateView(OwnerUpdateView):`
- `class TranscriptionDeleteView(OwnerDeleteView):`
- `class SegmentListView(OwnerListView):`
- `class SegmentDetailView(OwnerDetailView):`
- `class SegmentUpdateView(OwnerUpdateView):`

## translations

### admin.py
- `class TranslationAdmin(admin.ModelAdmin):`
- `class WhisperModelAdmin(admin.ModelAdmin):`
- `class TranslationMapAdmin(admin.ModelAdmin):`
- `class ArgosModelAdmin(admin.ModelAdmin):`
- `class MarianModelAdmin(admin.ModelAdmin):`

### apps.py
- `class TranslationsConfig(AppConfig):`

### forms.py
- `class TranslationSelectForm(forms.Form):`
- `class TranslationForm(forms.ModelForm):`
- `class SegmentForm(forms.ModelForm):`

### models.py
- `class Translation(models.Model):`
- `class TranslationSegment(models.Model):`
- `class TranslationWord(models.Model):`
- `class TranslationMap(models.Model):`
- `class WhisperModel(models.Model):`
- `class ArgosModel(models.Model):`
- `class MarianModel(models.Model):`

### tasks.py
- `def _mark_translation_failed(media, translation, exc):`
- `class BaseTaskWithRetry(Task):`
- `def translate_captions_task(self, media_id, user_id, target_language, target_language_code):`
- `def translate_captions_task_foreign(self, media_id, user_id, translation_id, target_language_id):`

### utils/argos_local.py
- `class ArgosTranslator:`

### utils/marian_local.py
- `def get_marian_model(src, tgt):`
- `def translate_lang_to_lang(media_id, user_id, segments, src, tgt):`

### utils/redistribute.py
- `def redistribute_text(translated_text, segments):`

### utils/sentence_grouping.py
- `class SentenceGroup:`
- `def group_segments_into_sentences(segments):`

### utils/translate_local.py
- `def group_segments_into_sentences(segments, pause_threshold=0.7, max_chars=500):`
- `def translate_sentence_groups(sentence_groups, target_language):`
- `def split_translation_by_duration(sentence_group):`
- `def translate_segments_preserving_timing(segments, target_language):`

### utils/translator.py
- `class Translator:`

### utils/whisper_local.py
- `def compute_confidence(seg):`
- `def get_whisper_model(model_size, device_type, compute_type):`
- `def translate_to_srt(media_id, user_id, audio_path, target_language_code):`

### views.py
- `def seconds_to_hhmmss(x, pos):`
- `class TranslationConfidenceGraphView(LoginRequiredMixin, View):`
- `class TranslationConfidenceView(OwnerDetailView):`
- `def TranslationDownload(request, pk):`
- `def TranslationDownloadText(request, pk):`
- `def TranslationDownloadCSV(request, pk):`
- `def TranslationDownloadWord(request, pk):`
- `class TranslationQueueView(OwnerFormView):`
- `class TranslationQueueEnglishView(LoginRequiredMixin, View):`
- `class TranslationTriggerView(LoginRequiredMixin, View):`
- `class TranslationListView(OwnerListView):`
- `class TranslationDetailView(OwnerDetailView):`
- `class TranslationTextDetailView(OwnerDetailView):`
- `class TranslationUpdateView(OwnerUpdateView):`
- `class TranslationDeleteView(OwnerDeleteView):`
- `class SegmentListView(OwnerListView):`
- `class SegmentDetailView(OwnerDetailView):`
- `class SegmentUpdateView(OwnerUpdateView):`
- `class SegmentDeleteView(OwnerDeleteView):`

## uploads

### admin.py
- `class ChunkedUploadAdmin(admin.ModelAdmin):`

### apps.py
- `class UploadsConfig(AppConfig):`

### management/commands/cleanup_incomplete_uploads.py
- `class Command(BaseCommand):`

### models.py
- `class ChunkedUpload(models.Model):`

### signals.py
- `def delete_media_file(sender, instance, **kwargs):`
- `def delete_old_file_on_change(sender, instance, **kwargs):`
- `def delete_replaced_files(sender, instance, **kwargs):`

### tasks.py
- `def cleanup_incomplete_uploads_task(self):`

### views.py
- `class ChunkedUploadPageView(LoginRequiredMixin, TemplateView):`
- `class ChunkedUploadInitView(LoginRequiredMixin, View):`
- `class ChunkedUploadView(LoginRequiredMixin, View):`
- `class ChunkedUploadStatusView(LoginRequiredMixin, View):`
- `class ChunkedUploadCompleteView(LoginRequiredMixin, View):`
- `class ChunkedUploadCancelView(LoginRequiredMixin, View):`

## pollydub (project package)

### backends.py
- `class SpacesBaseStorage(S3Boto3Storage):`
- `class StaticStorage(ManifestFilesMixin, SpacesBaseStorage):`
- `class MediaStorage(SpacesBaseStorage):`
- `class PrivateMediaStorage(SpacesBaseStorage):`

### celery.py
- `def setup_dynamic_logging(**kwargs):`
- `def refresh_log_levels_before_task(*args, **kwargs):`

## Non-app

### manage.py
- `def main():`
