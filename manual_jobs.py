"""Load manually reviewed official recruitment notices.

The JSON source is intentionally separate from the scraper output. Each
entry must carry an explicit manual_verified flag and a verifiable official
notification URL. Invalid entries fail the job-fetch run instead of being
silently downgraded or published as ordinary scraped data.
"""
import json
from pathlib import Path
from urllib.parse import urlparse

from job_schema import is_official_url, parse_date
from storage import is_valid_job_id

DEFAULT_PATH = Path(__file__).with_name("manual_official_jobs.json")


def load_manual_official_jobs(path=DEFAULT_PATH):
    """Return validated manually reviewed official records."""
    source_path = Path(path)
    if not source_path.exists():
        return []

    with source_path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    records = payload.get("jobs") if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise ValueError("manual_official_jobs.json must contain a jobs array")

    validated = []
    for index, raw in enumerate(records):
        prefix = "manual official job at index %d" % index
        if not isinstance(raw, dict):
            raise ValueError(prefix + " must be an object")
        job = dict(raw)

        if job.get("manual_verified") is not True:
            raise ValueError(prefix + " is missing manual_verified=true")
        if not is_valid_job_id(job.get("id")):
            raise ValueError(prefix + " has an invalid id")
        if not job.get("title") or not job.get("organization"):
            raise ValueError(prefix + " needs a title and organization")
        if len(str(job.get("description") or "").strip()) < 200:
            raise ValueError(prefix + " needs a factual description of at least 200 characters")

        notification_url = job.get("official_notification_url")
        if not is_official_url(notification_url):
            raise ValueError(prefix + " needs an HTTPS official notification URL")

        source = str(job.get("source") or "").strip()
        source_url = source if "://" in source else "https://" + source
        if not is_official_url(source_url):
            raise ValueError(prefix + " source is not a recognized official authority")
        source_host = (urlparse(source_url).hostname or "").lower()
        notification_host = (urlparse(notification_url).hostname or "").lower()
        if not (notification_host == source_host or notification_host.endswith("." + source_host)):
            raise ValueError(prefix + " notification host does not match the declared official source")

        dates = job.get("important_dates") or {}
        if not parse_date(dates.get("last_date") or job.get("last_date")):
            raise ValueError(prefix + " needs a parseable official last date")

        application_url = job.get("official_application_url")
        if application_url and not is_official_url(application_url):
            raise ValueError(prefix + " application URL must belong to a recognized official authority")
        portal_url = job.get("application_portal_url")
        if portal_url:
            parsed_portal = urlparse(str(portal_url).strip())
            if parsed_portal.scheme != "https" or not parsed_portal.netloc:
                raise ValueError(prefix + " application portal URL must be HTTPS")

        job.setdefault("url", notification_url)
        job.setdefault("original_source_url", notification_url)
        job.setdefault("links", [notification_url])
        validated.append(job)

    return validated
