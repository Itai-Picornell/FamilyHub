"""
Family Hub Slack Bot - voice note transcription (Amazon Transcribe, batch).

Slack voice note -> upload to S3 -> StartTranscriptionJob (es-ES) -> poll ->
fetch transcript text. boto3 only, no external dependencies. The uploaded audio
and the job are cleaned up afterwards (the transcript auto-expires).

Why batch and not streaming: streaming needs an external async SDK; batch is
pure boto3 and the ~20-40s latency is fine for a family bot. Amazon Transcribe's
free tier (60 min/month for the first 12 months) covers our light use.
"""

import json
import logging
import time
import urllib.request
import uuid
from functools import cache
from typing import Any

import boto3

logger = logging.getLogger()

# Amazon Transcribe is NOT available in eu-south-2 (Spain), so the transcription
# sub-feature — and its input S3 bucket, which Transcribe requires in the SAME
# region — live in eu-west-1 (Ireland). The rest of the app stays in eu-south-2;
# the Lambda just makes cross-region calls (S3/Transcribe ARNs are region-agnostic).
TRANSCRIBE_REGION = "eu-west-1"

UPLOADS_BUCKET = "family-hub-audio"
LANGUAGE_CODE = "es-ES"
POLL_INTERVAL_SECONDS = 3
# Batch Transcribe optimizes for throughput, not latency: even a few-second clip
# usually takes 60-150s end to end (queue + processing). Keep this comfortably
# below the Lambda timeout (set to 180s).
MAX_WAIT_SECONDS = 150
TRANSCRIPT_TIMEOUT_SECONDS = 10

# Slack audio mimetype -> Amazon Transcribe MediaFormat.
MEDIA_FORMATS = {
    "audio/mp4": "mp4",
    "audio/m4a": "mp4",
    "audio/x-m4a": "mp4",
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/ogg": "ogg",
    "audio/webm": "webm",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/wave": "wav",
    "audio/amr": "amr",
    "audio/flac": "flac",
}


@cache
def s3_client() -> Any:
    return boto3.client("s3", region_name=TRANSCRIBE_REGION)


@cache
def transcribe_client() -> Any:
    return boto3.client("transcribe", region_name=TRANSCRIBE_REGION)


def media_format(mimetype: str) -> str | None:
    """Map a Slack file mimetype to a Transcribe MediaFormat, or None if unsupported."""
    return MEDIA_FORMATS.get(mimetype.split(";")[0].strip().lower())


def _read_transcript(uri: str) -> str:
    with urllib.request.urlopen(uri, timeout=TRANSCRIPT_TIMEOUT_SECONDS) as response:  # noqa: S310
        data = json.loads(response.read())
    transcripts = data.get("results", {}).get("transcripts", [])
    return " ".join(t.get("transcript", "") for t in transcripts).strip()


def transcribe_audio(audio: bytes, fmt: str) -> str:
    """Upload audio, run a batch Transcribe job and return the recognized text.

    Cleans up the S3 object and the job afterwards. Raises on failure/timeout.
    """
    job_name = f"familyhub-{uuid.uuid4().hex}"
    key = f"audio/{job_name}.{fmt}"
    s3, tr = s3_client(), transcribe_client()

    s3.put_object(Bucket=UPLOADS_BUCKET, Key=key, Body=audio)
    try:
        # MediaFormat is omitted on purpose: Amazon Transcribe auto-detects it
        # from the file, which is more robust for whatever container Slack uses.
        tr.start_transcription_job(
            TranscriptionJobName=job_name,
            LanguageCode=LANGUAGE_CODE,
            Media={"MediaFileUri": f"s3://{UPLOADS_BUCKET}/{key}"},
        )
        deadline = time.time() + MAX_WAIT_SECONDS
        while time.time() < deadline:
            job = tr.get_transcription_job(TranscriptionJobName=job_name)["TranscriptionJob"]
            status = job["TranscriptionJobStatus"]
            if status == "COMPLETED":
                return _read_transcript(job["Transcript"]["TranscriptFileUri"])
            if status == "FAILED":
                raise RuntimeError(job.get("FailureReason", "transcription failed"))
            time.sleep(POLL_INTERVAL_SECONDS)
        raise TimeoutError("transcription timed out")
    finally:
        _cleanup(key, job_name)


def _cleanup(key: str, job_name: str) -> None:
    """Best-effort removal of the uploaded audio and the job (transcript auto-expires)."""
    s3, tr = s3_client(), transcribe_client()
    try:
        s3.delete_object(Bucket=UPLOADS_BUCKET, Key=key)
    except Exception:  # noqa: BLE001 - cleanup is best-effort
        logger.warning("Could not delete audio %s", key, exc_info=True)
    try:
        tr.delete_transcription_job(TranscriptionJobName=job_name)
    except Exception:  # noqa: BLE001 - cleanup is best-effort
        logger.warning("Could not delete transcription job %s", job_name, exc_info=True)
