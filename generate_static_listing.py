#!/usr/bin/env python3
"""Render an HTML fallback of current, official-verified job cards.

The client-side app replaces these cards after it loads the full manifest.
If JavaScript or the manifest request is unavailable, crawlers and visitors
still receive a useful snapshot of verified, active recruitment notices.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from detail_pages import is_indexable_detail_job
from storage import is_valid_job_id

ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = ROOT / "jobs" / "job_manifest.json"
INDEX_PATH = ROOT / "index.html"
START_MARKER = "<!-- STATIC-VERIFIED-JOBS:START -->"
END_MARKER = "<!-- STATIC-VERIFIED-JOBS:END -->"
MAX_CARDS = 12


def _text(value: object) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _escape(value: object) -> str:
    return html.escape(_text(value), quote=True)


def _location(job: dict) -> str:
    location = job.get("location") or job.get("district") or ""
    if isinstance(location, dict):
        parts = [location.get("addressLocality"), location.get("addressRegion")]
        return ", ".join(_text(part) for part in parts if _text(part))
    return _text(location)


def _last_date(job: dict) -> str:
    dates = job.get("important_dates") or {}
    return _text(dates.get("last_date") or job.get("last_date"))


def _card(job: dict) -> str:
    job_id = _escape(job.get("id"))
    title = _escape(job.get("title") or job.get("job_title"))
    source = _escape(job.get("source") or job.get("organization"))
    category = _escape(job.get("category") or "Government Recruitment")
    description = _text(job.get("description"))
    if len(description) > 360:
        description = description[:357].rsplit(" ", 1)[0] + "..."
    description = _escape(description)
    location = _escape(_location(job))
    last_date = _escape(_last_date(job))
    return f"""<article class="job-card" data-job-id="{job_id}" data-static-fallback="true">
    <div class="job-header">
      <div>
        <h3 class="job-title">{title}</h3>
        <p class="job-source">{source}</p>
      </div>
      <span class="job-category">{category}</span>
      <span class="trust-official" title="Checked against the official recruiting authority">Official source</span>
    </div>
    <p class="job-description">{description}</p>
    <div class="job-meta">
      <span class="job-date">Last Date: {last_date}</span>
      <span class="job-location">{location}</span>
      <a href="job/{job_id}/" class="view-details-link">View verified details</a>
    </div>
  </article>"""


def render_static_cards(jobs: list[dict], limit: int = MAX_CARDS) -> str:
    """Return only current jobs that pass the same strict detail-page gate."""
    eligible = [
        job for job in jobs
        if is_valid_job_id(str(job.get("id") or ""))
        and is_indexable_detail_job(job)
    ]
    eligible.sort(
        key=lambda job: (
            _text(job.get("last_verified")),
            _text(job.get("published_date")),
            _text(job.get("title") or job.get("job_title")),
        ),
        reverse=True,
    )
    cards = eligible[:max(1, int(limit))]
    note = (
        '<p class="static-job-snapshot-note" role="status">'
        'Showing active vacancies checked against official recruiting sources. '
        'The full searchable job list loads when JavaScript is available.'
        '</p>'
    )
    if not cards:
        return (
            '<div class="no-jobs static-job-empty">'
            '<h3>No active official-verified vacancies are available right now.</h3>'
            '<p>Check the recruiting authority\'s official website for the latest notice. '
            'We do not label unverified or expired records as official vacancies.</p>'
            '</div>'
        )
    return note + "\n" + "\n".join(_card(job) for job in cards)


def update_index(index_html: str, jobs: list[dict]) -> str:
    start = index_html.find(START_MARKER)
    end = index_html.find(END_MARKER)
    if start < 0 or end < 0 or end < start:
        raise ValueError("index.html is missing static verified jobs markers")
    content_start = start + len(START_MARKER)
    return (
        index_html[:content_start]
        + "\n"
        + render_static_cards(jobs)
        + "\n"
        + index_html[end:]
    )


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    jobs = manifest.get("jobs") if isinstance(manifest, dict) else []
    if not isinstance(jobs, list):
        raise ValueError("job_manifest.json must contain a jobs array")
    current = INDEX_PATH.read_text(encoding="utf-8")
    updated = update_index(current, jobs)
    if updated != current:
        INDEX_PATH.write_text(updated, encoding="utf-8")
        print(f"Rendered {sum(1 for job in jobs if is_valid_job_id(str(job.get('id') or '')) and is_indexable_detail_job(job))} official-verified fallback job cards.")
    else:
        print("Static verified job fallback is already up to date.")


if __name__ == "__main__":
    main()
