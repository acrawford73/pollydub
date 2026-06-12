import datetime
from datetime import timedelta
import logging
import shutil
import tempfile
from pathlib import Path

from celery import shared_task, chain, group, Task
from django.conf import settings
from django.utils import timezone
from django.core.files import File
from django.db import transaction

from files.models import Media
from transcriptions.models import Transcription
from .models import Summary, Keyword, SummaryKeyword

from .import utils

logger = logging.getLogger('ollama')


# All tasks use these retry parameters
class BaseTaskWithRetry(Task):
	""" Class for retrying tasks with a delay and exponential backoff. """
	autoretry_for = (Exception,)
	retry_kwargs = {'max_retries': 1, 'countdown': 10}
	retry_backoff = True


@shared_task(bind=True, base=BaseTaskWithRetry)
def ollama_summary_task(self, media_id, user_id, transcription_id):
	""" Generate a summary for transcription text using Ollama. """

	# Get the transcription text for the media
	transcription = Transcription.objects.select_related('owner', 'original_language').get(pk=transcription_id)
	transcription_text = transcription.transcription_segments.all().values_list('text', flat=True)
	
	# join all the segments so that they form sentences
	sentence_groups = group_segments_into_sentences(transcription_text)
	transcription_text = " ".join([group["text"] for group in sentence_groups if group["text"].strip()])
	if not transcription_text:
		logger.error(f"No transcription text found for media: media={media_id}, user={user_id}")
		return None
	
	# Generate a summary for the transcription text
	summary, keywords = utils.generate_summary(transcription_text)

	if not summary.strip():
		logger.error(f"No summary found for media: media={media_id}, user={user_id}")
		return None
	
	# using atomic transaction save the summary and keywords records
	try:
		with transaction.atomic():
			summary = (
				Summary.objects.select_for_update()
				.filter(transcription=transcription, owner=user_id)
				.order_by("-updated_at")
				.first()
			)
			if summary:
				summary.summary_text = summary
				summary.language = language
				summary.save()
			else:
				summary = Summary.objects.create(
					transcription=transcription,
					owner=user_id,
					summary_text=summary.summary_text,
					language=language,
				)
			
			Summary.objects.filter(transcription=transcription).exclude(pk=summary.pk).delete()

			Keyword.objects.filter(summary=summary).delete()

			Keyword.objects.bulk_create(
				[
					Keyword(
						summary=summary, 
						keyword=keyword,
						# weight=weight,
					)
					for keyword in keywords
				]
			)

		summary.status = Summary.Status.COMPLETE
		summary.save(update_fields=['status'])
		logger.debug("Summary status updated: status=%s, task=ollama_summary_task, summary=%s, media=%s, user=%s", summary.status, summary.id, media.id, user_id)

	except Exception as e:
		logger.error(f"Error generating Ollama summary for media: task=ollama_summary_task, media={media_id}, user={user_id}, error={e}")
		raise RuntimeError(f"Error generating Ollama summary for media: task=ollama_summary_task, media={media_id}, user={user_id}, error={e}") from e

	logger.info(f"Ollama summary generated successfully: summary={summary.id}, task=ollama_summary_task, media={media_id}, user={user_id}")
	return summary.id