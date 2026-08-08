# Django Class and Function Inventory

Auto-generated inventory of the full source line of each module-level `class`, `def`, and `async def` in each Django app under `src/`, plus the `pollydub` project package. Methods and nested definitions are omitted. `**/migrations/**` paths are excluded. Files with no top-level classes or functions are omitted.

Regenerate:

```
python scripts/generate_django_inventory.py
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

### context_processors.py
- `def seo(request):`

### management/commands/cleanup_task_results.py
- `class Command(BaseCommand):`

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
- `def cleanup_task_results(self):`

### templatetags/core_filters.py
- `def row(extra_classes=""):`
- `def endrow():`
- `def col(extra_classes=""):`
- `def endcol():`
- `def query_param(query_dict, key):`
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
- `class Guidelines(LoginRequiredMixin, TemplateView):`
- `class FAQ(TemplateView):`
- `class Pricing(TemplateView):`
- `class Robots(TemplateView):`
- `class Security(TemplateView):`

## custom_auth

### admin.py
- `class SessionAdmin(admin.ModelAdmin):`
- `class CustomUserAdmin(UserAdmin):`
- `class UserProfileAdmin(admin.ModelAdmin):`
- `class SuspensionReasonAdmin(admin.ModelAdmin):`

### apps.py
- `class CustomAuthConfig(AppConfig):`

### forms.py
- `class CustomRegistrationForm(RegistrationForm):`
- `class CustomAuthenticationForm(AuthenticationForm):`
- `class UserProfileSettingsForm(forms.Form):`

### management/commands/revoke_expired_api_keys.py
- `class Command(BaseCommand):`

### mixins.py
- `class NotSuspendedMixin:`

### models.py
- `class SuspensionReason(models.Model):`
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

### tasks.py
- `class BaseTaskWithRetry(Task):`
- `def revoke_expired_api_keys(self):`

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

- `class NoBreakAfterAdmin(admin.ModelAdmin):`
- `class InterjectionAdmin(admin.ModelAdmin):`
- `class ConjunctionAdmin(admin.ModelAdmin):`

- `class ProfanityPhraseAdmin(admin.ModelAdmin):`
- `class ProfanityFilterAdmin(admin.ModelAdmin):`

### apps.py
- `class DictionariesConfig(AppConfig):`

### forms.py
- `class DictionaryForm(forms.ModelForm):`
- `class DictionaryUserForm(forms.ModelForm):`

- `class ConjunctionForm(forms.ModelForm):`
- `class NoBreakAfterForm(forms.ModelForm):`

- `class InterjectionForm(forms.ModelForm):`
- `class ProfanityPhraseForm(forms.ModelForm):`

### models.py
- `class Dictionary(models.Model):`
- `class DictionaryUser(models.Model):`

- `class Conjunction(models.Model):`
- `class NoBreakAfter(models.Model):`
- `class Interjection(models.Model):`

- `class ProfanityPhrase(models.Model):`
- `class ProfanityFilter(models.Model):`

### tests.py
- `def word(token, start, end):`
- `class NormalizeTokenForMatchTests(SimpleTestCase):`
- `class ApplyDictionaryToWordsTests(SimpleTestCase):`

### utils.py
- `def get_profanity_filter_for_user(user_id):`
- `def redact_phrase(phrase, filter_type):`
- `def split_token_edge_punctuation(token):`
- `def normalize_token_for_match(token):`
- `def replacement_with_edge_punctuation(replacement, leading, trailing):`
- `def build_dictionary_maps(entries):`
- `def apply_dictionary_to_words(words, entries):`
- `def apply_profanity_filter_to_text(text, language, user_id):`

### views.py
- `def initial_language_english():`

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

- `class ConjunctionListView(LoginRequiredMixin, ListView):`
- `class ConjunctionDetailView(LoginRequiredMixin, DetailView):`
- `class ConjunctionCreateView(LoginRequiredMixin, CreateView):`
- `class ConjunctionUpdateView(LoginRequiredMixin, UpdateView):`
- `class ConjunctionDeleteView(LoginRequiredMixin, DeleteView):`

- `class NoBreakAfterListView(LoginRequiredMixin, ListView):`
- `class NoBreakAfterDetailView(LoginRequiredMixin, DetailView):`
- `class NoBreakAfterCreateView(LoginRequiredMixin, CreateView):`
- `class NoBreakAfterUpdateView(LoginRequiredMixin, UpdateView):`
- `class NoBreakAfterDeleteView(LoginRequiredMixin, DeleteView):`

- `class InterjectionListView(LoginRequiredMixin, ListView):`
- `class InterjectionDetailView(LoginRequiredMixin, DetailView):`
- `class InterjectionCreateView(LoginRequiredMixin, CreateView):`
- `class InterjectionUpdateView(LoginRequiredMixin, UpdateView):`
- `class InterjectionDeleteView(LoginRequiredMixin, DeleteView):`

- `class ProfanityPhraseListView(LoginRequiredMixin, ListView):`
- `class ProfanityPhraseDetailView(LoginRequiredMixin, DetailView):`
- `class ProfanityPhraseCreateView(LoginRequiredMixin, CreateView):`
- `class ProfanityPhraseUpdateView(LoginRequiredMixin, UpdateView):`
- `class ProfanityPhraseDeleteView(LoginRequiredMixin, DeleteView):`

- `class ProfanityFilterListView(LoginRequiredMixin, ListView):`
- `class ProfanityFilterDetailView(LoginRequiredMixin, DetailView):`
- `class ProfanityFilterCreateView(LoginRequiredMixin, CreateView):`
- `class ProfanityFilterUpdateView(LoginRequiredMixin, UpdateView):`
- `class ProfanityFilterDeleteView(LoginRequiredMixin, DeleteView):`

## downloads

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
- `class DubTypeAdmin(admin.ModelAdmin):`
- `class DubEngineAdmin(admin.ModelAdmin):`
- `class DubMapAdmin(admin.ModelAdmin):`

### apps.py
- `class DubsConfig(AppConfig):`

### forms.py
- `class DubSelectTranslationForm(forms.Form):`

### models.py
- `class Voice(models.Model):`
- `def dub_path(instance, filename):`
- `class Dub(models.Model):`
- `class DubType(models.Model):`
- `class DubPlaylist(models.Model):`
- `class DubEngine(models.Model):`
- `class DubMap(models.Model):`

### tasks.py
- `class BaseTaskWithRetry(Task):`
- `def dub_task(self, media_id, user_id, target_language_id, target_language_code, voice_id):`
- `def prep_dub_audio_preview_task(self, dub_id, media_id, user_id):`
- `def prep_dub_audio_voiceover_task(self, media_id, user_id, dub_type, subtitle_type, language_ids):`
- `def prep_dub_audio_task(self, media_id, user_id, dub_type, subtitle_type, language_ids):`
- `def calculate_checksum_task(self, dub_id):`
- `def cleanup_dub_temp_files_task(self):`

### utils/ffmpeg.py
- `def verify_dubbed_audio_files_exist(media_id, user_id, dub_id, playlist):`
- `def create_dub_audio(media_id, user_id, dub_id, dub_type, target_language_code, dub_media_path, voice_name_kokoro):`

### utils/kokoro.py
- `def validate_kokoro_models_path(media_id=None, user_id=None):`
- `def get_kokoro_model():`
- `def cleanup_dub_temp_folder(dub_dir_temp, media_id, user_id):`
- `def create_dub(media_id, user_id, target_language_id, target_language_code, voice_name_kokoro):`

### views.py
- `class DubQueueView(OwnerFormView):`
- `class DubDownloadPreviewView(LoginRequiredMixin, View):`
- `class DubTaskStatusJSONView(LoginRequiredMixin, View):`
- `class DubDeleteView(OwnerDeleteView):`

## encodes

### admin.py
- `class EncodeAdmin(admin.ModelAdmin):`
- `class EncodeProfileAdmin(admin.ModelAdmin):`
- `class EncodeMultiSubLanguageAdmin(admin.ModelAdmin):`

### apps.py
- `class EncodesConfig(AppConfig):`

### forms.py
- `def dub_missing_message(language_names):`
- `class EncodeSelectTranscriptionForm(forms.Form):`
- `class EncodeSelectTranslationForm(forms.Form):`
- `class EncodeSelectTranslationDubForm(forms.Form):`

### models.py
- `class EncodeProfile(models.Model):`
- `def encode_path(instance, filename):`
- `class Encode(models.Model):`
- `class EncodeMultiSubLanguage(models.Model):`

### queues.py
- `def redirect_encode_form_errors(request, media, form):`
- `def queue_transcription_encode(request, pk, subtitle_type):`
- `def queue_translation_encode(request, pk, subtitle_type):`
- `def queue_translation_encode_dub(request, pk, subtitle_type):`

### tasks.py
- `def create_srt_file(segments, file_path, language, user_id, subtitle_type=None):`
- `def cleanup_encode_file(path, media_id, user_id, context="cleanup"):`
- `class BaseTaskWithRetry(Task):`
- `def encode_caption_task(self, media_id, stt_type, subtitle_type, target_language_ids=None):`
- `def encode_caption_dub_task(self, media_id, user_id, dub_type, stt_type, subtitle_type, dub_ids=None, target_language_ids=None):`
- `def calculate_checksum_task(self, encode_id):`
- `def cleanup_encode_temp_files_task(self):`

### utils/ffmpeg.py
- `def encode_hardsub(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_font, font_style, font_size):`
- `def encode_softsub(media_id, user_id, src_media_path, srt_path, encode_path, language_code, language_name_native):`
- `def encode_multisub(media_id, user_id, src_media_path, encode_path, subtitle_inputs):`

- `def encode_hardsub_dub(media_id, user_id, dub_id, dub_type, dub_audio_path, src_media_path, srt_path, encode_path, language_code, language_name_native, language_font, font_style, font_size):`
- `def encode_softsub_dub(media_id, user_id, dub_id, dub_type, dub_audio_path, src_media_path, srt_path, encode_path, language_code, language_name_native):`
- `def encode_multisub_dub(media_id, user_id, dub_type, src_media_path, encode_path, dub_sub_data):`

- `def get_video_metadata(file_path):`
- `def get_audio_metadata(file_path):`

### views.py
- `class EncodeQueueTranscriptionHardSubView(OwnerView):`
- `class EncodeQueueTranscriptionSoftSubView(OwnerView):`

- `class EncodeQueueTranslationHardSubView(OwnerView):`
- `class EncodeQueueTranslationSoftSubView(OwnerView):`
- `class EncodeQueueTranslationMultiSubView(OwnerView):`
- `class EncodeQueueTranslationHardSubDubView(OwnerView):`
- `class EncodeQueueTranslationSoftSubDubView(OwnerView):`
- `class EncodeQueueTranslationMultiSubDubView(OwnerView):`

- `class EncodeDownloadView(LoginRequiredMixin, View):`
- `class EncodeTaskStatusJSONView(LoginRequiredMixin, View):`
- `class EncodeDeleteView(OwnerDeleteView):`

## files

### admin.py
- `class ContentTypeAdmin(admin.ModelAdmin):`
- `class MediaAdmin(admin.ModelAdmin):`
- `class MediaStatusAdmin(admin.ModelAdmin):`
- `class MediaFormatAdmin(admin.ModelAdmin):`

### apps.py
- `class FilesConfig(AppConfig):`

### forms.py
- `class MediaForm(forms.ModelForm):`

### management/commands/backfill_media_orientation.py
- `class Command(BaseCommand):`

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
- `def add_file_name(file_names, file_field):`
- `def collect_media_storage_files_on_record_delete(sender, instance, **kwargs):`
- `def delete_media_storage_on_record_delete(sender, instance, **kwargs):`
- `def delete_old_file_on_change(sender, instance, **kwargs):`
- `def delete_replaced_files(sender, instance, **kwargs):`

### tasks.py
- `def update_cache_status(media_id, status, progress, user_id):`
- `class BaseTaskWithRetry(Task):`
- `def extract_audio_task(self, media_id, user_id):`
- `def extract_audio_dub_task(self, media_id, user_id):`
- `def calculate_checksum_task(self, media_id):`

### utils/ffmpeg.py
- `def run_cmd(cmd, env=None):`
- `def probe(path):`
- `def ffprobe_duration(media_file: Path, media_id: str) -> float:`
- `def extract_audio_whisper(src_path, out_path, media_id, user_id):`
- `def extract_audio_dub(src_path, out_path, media_id, user_id):`
- `def validate_video_file(file_path):`
- `def validate_audio_file(file_path):`
- `def find_audio_snr(src_path, media_id, user_id):`
- `def extract_audio_segment(src_path, out_path, duration):`

### utils/storage.py
- `def storage_supports_local_path(storage) -> bool:`
- `def materialize_file_field_to_local(file_field: FieldFile) -> Tuple[Path, Optional[Callable[[], None]]]:`
- `def local_file_path(file_field: FieldFile) -> Tuple[Path, Optional[Callable[[], None]]]:`
- `def use_local_file(file_field: FieldFile) -> Generator[Path, None, None]:`
- `def resolve_media_source_path(media) -> Tuple[Path, Optional[Callable[[], None]]]:`
- `def attachment_download_url(file_field: FieldFile) -> str:`
- `def sha256_file_field(file_field: FieldFile) -> str:`
- `def delete_exact_storage_files(storage, prefix: str, file_names, user_id, media_id, context: str) -> int:`
- `def delete_media_storage_dir(user_id, media_id, context="media delete", file_names=None):`

### views.py
- `class MediaSelectView(LoginRequiredMixin, View):`
- `class MediaListView(OwnerListView):`
- `class MediaDetailView(OwnerDetailView):`
- `class MediaUpdateView(OwnerUpdateView):`
- `class MediaDeleteView(OwnerDeleteView):`
- `class MediaTaskStatusJSONView(LoginRequiredMixin, View):`
- `class MediaTriggerProcessView(LoginRequiredMixin, View):`
- `def MediaDownloadView(request, pk):`

## home

### apps.py
- `class CoreConfig(AppConfig):`

### views.py
- `class Home(TemplateView):`

## languages

### admin.py
- `class LanguageAdmin(admin.ModelAdmin):`
- `class FontAdmin(admin.ModelAdmin):`
- `class FontStyleAdmin(admin.ModelAdmin):`
- `class LanguageFontUserAdmin(admin.ModelAdmin):`

### apps.py
- `class LanguagesConfig(AppConfig):`

### forms.py
- `class LanguageFontUserForm(forms.ModelForm):`

### models.py
- `class FontStyle(models.Model):`
- `class Font(models.Model):`

- `class Language(models.Model):`
- `class LanguageFontUser(models.Model):`

### utils.py
- `def get_font_settings_for_user(user, language):`
- `def get_font_name_for_user(user, language):`

### views.py
- `def initial_language_english():`
- `class LanguageListView(LoginRequiredMixin, ListView):`
- `class FontListView(LoginRequiredMixin, ListView):`
- `class LanguageFontUserListView(OwnerListView):`
- `class LanguageFontUserCreateView(OwnerCreateView):`
- `class LanguageFontUserUpdateView(OwnerUpdateView):`
- `class LanguageFontUserDeleteView(OwnerDeleteView):`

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

## ollamaai

### admin.py
- `class SummaryAdmin(admin.ModelAdmin):`
- `class KeywordAdmin(admin.ModelAdmin):`

### apps.py
- `class OllamaAIConfig(AppConfig):`

### forms.py
- `class OllamaSummarySelectLanguageForm(forms.ModelForm):`

### models.py
- `class Summary(models.Model):`
- `class Keyword(models.Model):`

### tasks.py
- `class BaseTaskWithRetry(Task):`
- `def ollama_summary_task(self, media_id, user_id, transcription_id):`

### utils.py
- `def generate_summary(text):`
- `def combine_text(transcription_text):`

### views.py
- `class OllamaSummaryCreateView(LoginRequiredMixin, View):`
- `class OllamaSummaryStatusView(LoginRequiredMixin, View):`

## searches

### apps.py
- `class SearchesConfig(AppConfig):`

### models.py
- `class SearchHistory(models.Model):`

### views.py
- `class SearchView(OwnerTemplateView):`
- `class SearchResultsView(OwnerTemplateView):`
- `class SearchHistoryView(OwnerListView):`
- `class SearchHistoryDeleteView(OwnerDeleteView):`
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
- `class AlignmentModelAdmin(admin.ModelAdmin):`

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
- `class AlignmentModel(models.Model):`

### tasks.py
- `def mark_transcription_failed(media, transcription, exc):`
- `class BaseTaskWithRetry(Task):`
- `def transcribe_captions_task(self, media_id, user_id):`

### utils/srt_tools.py
- `def format_ts(t):`
- `def escape_vtt_text(text):`
- `def compute_confidence(seg):`
- `def join_words_for_srt(words):`
- `def words_list_for_segment(segment_words):`
- `def check_hard_constraints(text, duration, max_chars, max_duration):`
- `def check_soft_constraints(text, language):`
- `def check_no_break_after(text, language):`
- `def no_break_after_check(segments_text, language):`
- `def check_conjunction(text, language):`
- `def check_filler_words(text, language):`
- `def check_cps(text, duration):`
- `def apply_dictionary_replacements(words, language, user_id):`
- `def subtitle_segmentation_rules(words, max_chars, max_duration, min_duration, language, user_id):`

### utils/whisper_local.py
- `def get_whisper_model(model_size, device_type, compute_type):`
- `def detect_language(media_id, user_id, audio_path, max_segments):`
- `def compile_words(segments):`
- `def transcribe_to_srt(media_id, user_id, audio_path, language):`

### utils/whisperx_local.py
- `def load_align_model(language_code: str, device: str, model_dir: str | Path, model_name: str | None = None,) -> tuple:`

### views.py
- `def seconds_to_hhmmss(x, pos):`

- `class TranscriptionConfidenceGraphView(LoginRequiredMixin, View):`
- `class TranscriptionConfidenceView(OwnerDetailView):`

- `def TranscriptionDownloadSRT(request, pk):`
- `def TranscriptionDownloadVTT(request, pk):`
- `def TranscriptionDownloadText(request, pk):`
- `def TranscriptionDownloadCSV(request, pk):`
- `def TranscriptionDownloadWord(request, pk):`

- `class TranscriptionQueueView(LoginRequiredMixin, View):`
- `class TranscriptionTaskStatusJSONView(LoginRequiredMixin, View):`
- `class TranscriptionListView(OwnerListView):`
- `class TranscriptionSRTDetailView(OwnerDetailView):`
- `class TranscriptionVTTDetailView(OwnerDetailView):`
- `class TranscriptionTextDetailView(OwnerDetailView):`
- `class TranscriptionUpdateView(OwnerUpdateView):`

## translations

### admin.py
- `class TranslationAdmin(admin.ModelAdmin):`
- `class TranslationMapAdmin(admin.ModelAdmin):`
- `class TranslationEngineAdmin(admin.ModelAdmin):`
- `class WhisperModelAdmin(admin.ModelAdmin):`
- `class ArgosModelAdmin(admin.ModelAdmin):`

### apps.py
- `class TranslationsConfig(AppConfig):`

### forms.py
- `class TranslationSelectForm(forms.Form):`
- `class TranslationForm(forms.ModelForm):`
- `class SegmentForm(forms.ModelForm):`
- `class TranslationTextForm(forms.Form):`

### models.py
- `class Translation(models.Model):`
- `class TranslationSegment(models.Model):`
- `class TranslationWord(models.Model):`
- `class TranslationSentence(models.Model):`
- `class TranslationEngine(models.Model):`
- `class TranslationMap(models.Model):`
- `class WhisperModel(models.Model):`
- `class ArgosModel(models.Model):`

### tasks.py
- `def mark_translation_failed(media, translation, exc):`
- `class BaseTaskWithRetry(Task):`
- `def translate_captions_task(self, media_id, user_id, target_language, target_language_code):`
- `def translate_captions_task_foreign(self, media_id, user_id, target_language, target_language_code):`
- `def translate_text_task(self, user_id, text, original_language, target_language):`

### utils/argos_local.py
- `class ArgosTranslator:`
- `class ArgosTranslatorText:`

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
- `def group_segments_into_sentences_for_dubbing(segments, pause_threshold=0.7, max_chars=500):`

### utils/translator.py
- `class Translator:`

### utils/whisper_local.py
- `def compute_confidence(seg):`
- `def get_whisper_model(model_size, device_type, compute_type):`
- `def compile_words(segments):`
- `def translate_to_srt(media_id, user_id, audio_path, target_language):`

### views.py
- `def seconds_to_hhmmss(x, pos):`
- `class TranslationConfidenceGraphView(LoginRequiredMixin, View):`
- `class TranslationConfidenceView(OwnerDetailView):`

- `def TranslationDownloadSRT(request, pk):`
- `def TranslationDownloadVTT(request, pk):`
- `def TranslationDownloadText(request, pk):`
- `def TranslationDownloadCSV(request, pk):`
- `def TranslationDownloadWord(request, pk):`

- `class TranslationQueueView(OwnerFormView):`
- `class TranslationQueueEnglishView(LoginRequiredMixin, View):`
- `class TranslationQueueRetranslateView(LoginRequiredMixin, View):`
- `class TranslationTaskStatusJSONView(LoginRequiredMixin, View):`
- `class TranslationTextView(OwnerFormView):`
- `class TranslationListView(OwnerListView):`
- `class TranslationSRTDetailView(OwnerDetailView):`
- `class TranslationVTTDetailView(OwnerDetailView):`
- `class TranslationTextDetailView(OwnerDetailView):`
- `class TranslationUpdateView(OwnerUpdateView):`
- `class TranslationDeleteView(OwnerDeleteView):`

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
- `class ChunkedUploadInitView(LoginRequiredMixin, NotSuspendedMixin, View):`
- `class ChunkedUploadView(LoginRequiredMixin, NotSuspendedMixin, View):`
- `class ChunkedUploadStatusView(LoginRequiredMixin, NotSuspendedMixin, View):`
- `class ChunkedUploadCompleteView(LoginRequiredMixin, NotSuspendedMixin, View):`
- `class ChunkedUploadCancelView(LoginRequiredMixin, View):`

## pollydub (project package)

### backends.py
- `class SpacesBaseStorage(S3Boto3Storage):`
- `class StaticStorage(SpacesBaseStorage):`
- `class MediaStorage(SpacesBaseStorage):`
- `class PrivateMediaStorage(SpacesBaseStorage):`

### celery.py
- `def setup_dynamic_logging(**kwargs):`
- `def refresh_log_levels_before_task(*args, **kwargs):`
