import gc
import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from transcriptions.models import AlignmentModel
from transcriptions.utils.whisperx_local import DEFAULT_ALIGN_MODELS_TORCH


class Command(BaseCommand):
	"""
	Download WhisperX alignment models into WHISPERX_ALIGN_MODELS_PATH.

	HuggingFace models come from transcriptions.AlignmentModel.
	en/fr/de/es/it use torchaudio pipelines instead of AlignmentModel HF names.

	HF_HUB_OFFLINE and TRANSFORMERS_OFFLINE are unset for this process so
	downloads can run. Set HF_TOKEN if the Hub rate-limits anonymous access.

	python manage.py download_whisperx_models
	python manage.py download_whisperx_models --dry-run
	python manage.py download_whisperx_models --language ja --language pt
	python manage.py download_whisperx_models --skip-torch
	python manage.py download_whisperx_models --force
	"""
	help = 'Download WhisperX align models from AlignmentModel (HF) and torchaudio (en/fr/de/es/it).'

	def add_arguments(self, parser):
		parser.add_argument(
			'--dry-run',
			action='store_true',
			help='List models that would be downloaded without fetching files.',
		)
		parser.add_argument(
			'--force',
			action='store_true',
			help='Re-download even when the model is already cached locally.',
		)
		parser.add_argument(
			'--language',
			action='append',
			dest='languages',
			help='Limit to one language code. Repeat to pass several (e.g. --language ja --language pt).',
		)
		parser.add_argument(
			'--skip-torch',
			action='store_true',
			help='Do not download torchaudio pipelines for en/fr/de/es/it.',
		)
		parser.add_argument(
			'--skip-hf',
			action='store_true',
			help='Do not download HuggingFace models from AlignmentModel.',
		)

	def handle(self, *args, **options):
		dry_run = options['dry_run']
		force = options['force']
		languages = [code.lower() for code in (options['languages'] or [])]
		skip_torch = options['skip_torch']
		skip_hf = options['skip_hf']

		os.environ.pop('HF_HUB_OFFLINE', None)
		os.environ.pop('TRANSFORMERS_OFFLINE', None)
		os.environ['HF_HUB_OFFLINE'] = '0'
		os.environ['TRANSFORMERS_OFFLINE'] = '0'

		model_dir = settings.WHISPERX_ALIGN_MODELS_PATH
		os.makedirs(model_dir, exist_ok=True)
		self.stdout.write(f"WhisperX align model directory: {model_dir}")
		if os.environ.get('HF_TOKEN') or os.environ.get('HUGGING_FACE_HUB_TOKEN'):
			self.stdout.write('HuggingFace token is set.')
		else:
			self.stdout.write(self.style.WARNING('HF_TOKEN is not set; public models may still download.'))

		queryset = (
			AlignmentModel.objects.select_related('model_language')
			.exclude(model_name='')
			.order_by('model_language__language_code')
		)
		if languages:
			queryset = queryset.filter(model_language__language_code__in=languages)

		downloaded = 0
		skipped = 0
		failed = 0

		if not skip_torch:
			torch_codes = list(DEFAULT_ALIGN_MODELS_TORCH)
			if languages:
				torch_codes = [code for code in torch_codes if code in languages]
			for language_code in torch_codes:
				pipeline_name = DEFAULT_ALIGN_MODELS_TORCH[language_code]
				self.stdout.write(f"torchaudio: language={language_code}, model={pipeline_name}")
				if dry_run:
					skipped += 1
					continue
				try:
					import torchaudio
					bundle = getattr(torchaudio.pipelines, pipeline_name)
					if not force:
						try:
							align_model = bundle.get_model(dl_kwargs={'model_dir': str(model_dir), 'offline': True})
							del align_model
							gc.collect()
							self.stdout.write(self.style.SUCCESS(f"Already cached: language={language_code}, model={pipeline_name}"))
							skipped += 1
							continue
						except Exception:
							pass
					align_model = bundle.get_model(dl_kwargs={'model_dir': str(model_dir), 'offline': False})
					del align_model
					gc.collect()
					self.stdout.write(self.style.SUCCESS(f"Downloaded: language={language_code}, model={pipeline_name}"))
					downloaded += 1
				except Exception as exc:
					self.stdout.write(self.style.ERROR(f"Failed: language={language_code}, model={pipeline_name}, error='{exc}'"))
					failed += 1

		if not skip_hf:
			from huggingface_hub import snapshot_download

			for row in queryset:
				language_code = row.model_language.language_code
				model_name = row.model_name.strip()
				if language_code in DEFAULT_ALIGN_MODELS_TORCH:
					self.stdout.write(self.style.WARNING(
						f"Skipping AlignmentModel HF name, using torchaudio: language={language_code}, model={model_name}"
					))
					skipped += 1
					continue
				if '/' not in model_name:
					self.stdout.write(self.style.ERROR(
						f"Invalid HuggingFace repo id (expected org/name): language={language_code}, model={model_name}"
					))
					failed += 1
					continue
				self.stdout.write(f"huggingface: language={language_code}, model={model_name}")
				if dry_run:
					skipped += 1
					continue
				try:
					if not force:
						try:
							snapshot_download(repo_id=model_name, cache_dir=str(model_dir), local_files_only=True)
							self.stdout.write(self.style.SUCCESS(f"Already cached: language={language_code}, model={model_name}"))
							skipped += 1
							continue
						except Exception:
							pass
					snapshot_download(
						repo_id=model_name,
						cache_dir=str(model_dir),
						force_download=force,
					)
					self.stdout.write(self.style.SUCCESS(f"Downloaded: language={language_code}, model={model_name}"))
					downloaded += 1
				except Exception as exc:
					self.stdout.write(self.style.ERROR(f"Failed: language={language_code}, model={model_name}, error='{exc}'"))
					failed += 1

		prefix = '[dry-run] ' if dry_run else ''
		self.stdout.write(f"{prefix}Downloaded: {downloaded}, skipped: {skipped}, failed: {failed}")
		if failed:
			raise CommandError(f"Failed to download {failed} model(s).")
