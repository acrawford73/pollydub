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
from .models import Summary, Keyword

from .utils import generate_summary, combine_text


logger = logging.getLogger('ollamaai')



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
	transcription_text = transcription.transcription_segments.all()
	if not transcription_text:
		logger.error(f"No transcription text found for media: media={media_id}, user={user_id}")
		return RuntimeError(f"No transcription text found for media: media={media_id}, user={user_id}")
	
	# join all the segments so that they form sentences
	combined_text = combine_text(transcription_text)
	
	# Generate a summary for the combined text
	started_at = timezone.now()

	summary, keywords = generate_summary(combined_text)
	summary_text = summary.get('summary')
	keywords = keywords.get('keywords')

	finished_at = timezone.now()
	runtime = (finished_at - started_at).total_seconds()

	if not summary_text:
		logger.error(f"Ollama summary not returned for media: media={media_id}, user={user_id}")
		last_error = f"Ollama summary not returned for media: media={media_id}, user={user_id}"
	else:
		logger.debug(f"Summary: {summary_text}")

	if not keywords:
		logger.error(f"Ollama keywords not returned for media: media={media_id}, user={user_id}")
		last_error = f"Ollama keywords not returned for media: media={media_id}, user={user_id}"
	else:
		logger.debug(f"Keywords: {keywords}")

	if not summary_text and not keywords:
		logger.error(f"Ollama summary and keywords not returned for media: media={media_id}, user={user_id}")
		last_error = f"Ollama summary and keywords not returned for media: media={media_id}, user={user_id}"
		return RuntimeError(f"Ollama summary and keywords not returned for media: media={media_id}, user={user_id}")

	logger.debug(f"Summary: {summary_text}, media={media_id}, user={user_id}")
	logger.debug(f"Keywords: {keywords}, media={media_id}, user={user_id}")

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
				summary.summary_text = summary_text
				summary.language = transcription.original_language
				summary.owner = transcription.owner
				summary.started_at = started_at
				summary.finished_at = finished_at
				summary.runtime = runtime
				summary.status = Summary.Status.SUMMARIZING
				#summary.last_error = last_error
				summary.save(update_fields=[
					"summary_text",
					"language",
					"owner",
					"started_at",
					"finished_at",
					"runtime",
					"status",
				#	"last_error",
				])
			else:
				summary = Summary.objects.create(
					transcription=transcription,
					owner=transcription.owner,
					summary_text=summary_text,
					language=transcription.original_language,
					started_at=started_at,
					finished_at=finished_at,
					runtime=runtime,
					status=Summary.Status.SUMMARIZING,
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