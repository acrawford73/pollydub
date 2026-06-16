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
from django.contrib import messages

from files.models import Media
from transcriptions.models import Transcription
from .models import Summary, Keyword

from .utils import generate_summary, combine_text

OLLAMA_MODEL = settings.OLLAMA_MODEL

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

	# Check if summary status is already pending/queued/summarizing, if so then skip the generation.
	summary_record = Summary.objects.filter(
		transcription_id=transcription_id, 
		owner_id=user_id, 
		status__in=[
			Summary.Status.PENDING, 
			Summary.Status.QUEUED, 
			Summary.Status.SUMMARIZING,
		]).first()
	
	if summary_record:
		logger.info(f"Ollama summary generation already in progress: status={summary_record.status}, summary={summary_record.id}, task=ollama_summary_task, model={OLLAMA_MODEL}, media={media_id}, user={user_id}")
		messages.info(request, "Summary generation already in progress. Please check back in a few minutes.")
		logger.info(f"Ollama summary task skipped: task=ollama_summary_task, model={OLLAMA_MODEL}, media={media_id}, user={user_id}")
		return None

	logger.info(f"Ollama summary generation started: task=ollama_summary_task, model={OLLAMA_MODEL}, media={media_id}, user={user_id}")

	# Get the transcription text for the media
	transcription = Transcription.objects.select_related('owner', 'original_language').get(pk=transcription_id)
	transcription_text = transcription.transcription_segments.all()
	if not transcription_text:
		error = f"No transcription text found for media: task=ollama_summary_task, model={OLLAMA_MODEL}, media={media_id}, user={user_id}"
		logger.error(error)
		last_error = error
		return RuntimeError(error)
	
	# join all the segments so that they form sentences
	combined_text = combine_text(transcription_text)
	
	# Generate a summary for the combined text
	started_at = timezone.now()

	summary_text, keywords = generate_summary(combined_text)

	finished_at = timezone.now()
	runtime = round((finished_at - started_at).total_seconds(), 3)

	# Raise error if either summary or keywords are missing
	if not summary_text or not keywords:
		error = f"Ollama summary or keywords not returned for media: task=ollama_summary_task, model={OLLAMA_MODEL}, media={media_id}, user={user_id}"
		logger.error(error)
		last_error = error
		return RuntimeError(error)

	# Summary and Keywords are present

	# Using atomic transaction save the summary and keyword data
	try:
		with transaction.atomic():
			summary_record = (
				Summary.objects.select_for_update()
				.filter(transcription=transcription, owner_id=user_id)
				.order_by("-updated_at")
				.first()
			)
			if summary_record:
				summary_record.summary_text = summary_text
				summary_record.language = transcription.original_language
				summary_record.owner = transcription.owner
				summary_record.started_at = started_at
				summary_record.finished_at = finished_at
				summary_record.runtime = runtime
				summary_record.status = Summary.Status.SUMMARIZING
				summary_record.save(update_fields=[
					"summary_text",
					"language",
					"owner",
					"started_at",
					"finished_at",
					"runtime",
					"status",
				])
			else:
				summary_record = Summary.objects.create(
					transcription=transcription,
					owner=transcription.owner,
					summary_text=summary_text,
					language=transcription.original_language,
					started_at=started_at,
					finished_at=finished_at,
					runtime=runtime,
					status=Summary.Status.SUMMARIZING,
				)

			Summary.objects.filter(transcription=transcription).exclude(pk=summary_record.pk).delete()

			Keyword.objects.filter(summary=summary_record).delete()

			Keyword.objects.bulk_create(
				[
					Keyword(
						summary=summary_record,
						keyword=keyword,
					)
					for keyword in keywords
				]
			)

		summary_record.status = Summary.Status.COMPLETE
		summary_record.save(update_fields=['status'])
		logger.debug("Summary status updated: status=%s, task=ollama_summary_task, summary=%s, media=%s, user=%s", summary_record.status, summary_record.id, media_id, user_id)

	except Exception as e:
		summary_record.status = Summary.Status.FAILED
		summary_record.save(update_fields=['status'])
		logger.debug("Summary status updated: status=%s, task=ollama_summary_task, summary=%s, media=%s, user=%s", summary_record.status, summary_record.id, media_id, user_id)

		logger.error(f"Error generating Ollama summary for media: task=ollama_summary_task, model={OLLAMA_MODEL}, media={media_id}, user={user_id}, error={e}")
		raise RuntimeError(f"Error generating Ollama summary for media: task=ollama_summary_task, model={OLLAMA_MODEL}, media={media_id}, user={user_id}, error={e}") from e

	logger.info(f"Ollama summary generated successfully: summary={summary_record.id}, runtime={runtime}, task=ollama_summary_task, model={OLLAMA_MODEL}, media={media_id}, user={user_id}")
	return summary_record.id

