from copy import deepcopy
from datetime import date, timedelta

from generate_static_listing import render_static_cards, update_index


def valid_job():
    today = date.today()
    last_date = (today + timedelta(days=30)).strftime("%d-%m-%Y")
    posted_date = (today - timedelta(days=1)).strftime("%d-%m-%Y")
    return {
        "id": "official_123",
        "title": "Assistant Engineer Recruitment 2026",
        "job_title": "Assistant Engineer Recruitment 2026",
        "source": "recruitment.example.gov.in",
        "category": "Central Government",
        "status": "active",
        "verification_status": "official_verified",
        "employment_type": "FULL_TIME",
        "description_complete": True,
        "description": (
            "The recruiting authority has published a detailed notification for "
            "Assistant Engineer vacancies. Candidates should review the official "
            "eligibility conditions, required qualifications, application process, "
            "selection stages and supporting documents before submitting an application. "
            "The official notice is the controlling source for all requirements."
        ),
        "important_dates": {"last_date": last_date},
        "valid_through": last_date,
        "published_date": posted_date,
        "vacancies": 12,
        "organization": "Example Government Department",
        "qualification": "Bachelor's degree in Engineering",
        "location": "New Delhi",
        "official_notification_url": "https://recruitment.example.gov.in/notice",
        "official_application_url": "https://recruitment.example.gov.in/apply",
        "last_verified": today.isoformat(),
    }


def test_static_listing_includes_only_current_official_verified_jobs():
    official = valid_job()
    secondary = deepcopy(official)
    secondary["id"] = "secondary_123"
    secondary["verification_status"] = "secondary_source_only"
    expired = deepcopy(official)
    expired["id"] = "expired_123"
    expired["important_dates"] = {"last_date": (date.today() - timedelta(days=1)).strftime("%d-%m-%Y")}
    expired["valid_through"] = expired["important_dates"]["last_date"]

    markup = render_static_cards([official, secondary, expired])

    assert 'data-job-id="official_123"' in markup
    assert 'class="trust-official"' in markup
    assert 'href="job/official_123/"' in markup
    assert 'data-job-id="secondary_123"' not in markup
    assert 'data-job-id="expired_123"' not in markup


def test_static_listing_escapes_content_and_shows_official_deadline():
    job = valid_job()
    job["title"] = "Assistant <Engineer> & Officer"
    markup = render_static_cards([job])

    assert "Assistant &lt;Engineer&gt; &amp; Officer" in markup
    assert "Last Date:" in markup
    assert "Official source" in markup


def test_static_listing_shows_honest_empty_state_without_fabricating_jobs():
    markup = render_static_cards([])

    assert "No active official-verified vacancies are available right now." in markup
    assert 'class="trust-official"' not in markup
    assert 'data-job-id=' not in markup


def test_update_index_replaces_only_the_static_fallback_region():
    source = (
        "<main><div id=\"jobsGrid\">"
        "<!-- STATIC-VERIFIED-JOBS:START -->old"
        "<!-- STATIC-VERIFIED-JOBS:END -->"
        "</div></main>"
    )
    updated = update_index(source, [valid_job()])

    assert "old" not in updated
    assert 'data-job-id="official_123"' in updated
    assert "<main>" in updated and "</main>" in updated
