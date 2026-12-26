import json

import pytest
from datetime import date

import detail_pages
from detail_pages import is_indexable_detail_job
from job_schema import normalize_job
from manual_jobs import load_manual_official_jobs


def test_loads_curated_ipa_job_as_official_and_indexable(monkeypatch):
    monkeypatch.setattr(detail_pages, 'india_today', lambda: date(2026, 12, 26))
    jobs = load_manual_official_jobs()
    ipa = next(job for job in jobs if job["id"] == "ipa_alhw_je_2026")
    normalized = normalize_job(ipa)
    assert normalized["verification_status"] == "official_verified"
    assert normalized["status"] == "active"
    assert normalized["important_dates"]["last_date"] == "07-01-2027"
    assert normalized["vacancies"] == "28"
    assert normalized["official_application_url"].startswith("https://ipa.org.in/recruitment-view/")
    assert normalized["application_portal_url"] == "https://jobapply.in/IPA2026ALHW/"
    assert is_indexable_detail_job(normalized) is True


def test_rejects_manual_record_without_verified_official_notification(tmp_path):
    path = tmp_path / "manual.json"
    path.write_text(json.dumps({"jobs": [{
        "id": "unsafe", "title": "Example", "organization": "Example",
        "description": "x" * 250, "source": "example.com",
        "official_notification_url": "https://example.com/notice.pdf",
        "important_dates": {"last_date": "07-01-2027"},
        "manual_verified": True
    }]}), encoding="utf-8")
    with pytest.raises(ValueError, match="official notification URL"):
        load_manual_official_jobs(path)


def test_rejects_manual_record_without_explicit_review_flag(tmp_path):
    path = tmp_path / "manual.json"
    path.write_text(json.dumps({"jobs": [{
        "id": "example_1", "title": "Example", "organization": "Example",
        "description": "x" * 250, "source": "ipa.org.in",
        "official_notification_url": "https://ipa.org.in/notice.pdf",
        "important_dates": {"last_date": "07-01-2027"}
    }]}), encoding="utf-8")
    with pytest.raises(ValueError, match="manual_verified=true"):
        load_manual_official_jobs(path)
