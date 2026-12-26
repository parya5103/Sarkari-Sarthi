import json

import pytest

from job_schema import normalize_job
from job_indexing_policy import is_indexable_job
from manual_jobs import load_manual_official_jobs


def test_loads_curated_ipa_job_as_official_but_not_indexable():
    jobs = load_manual_official_jobs()
    ipa = next(job for job in jobs if job["id"] == "ipa_alhw_je_2026")
    normalized = normalize_job(ipa)
    assert normalized["verification_status"] == "official_verified"
    assert normalized["status"] == "active"
    assert normalized["important_dates"]["last_date"] == "07-01-2027"
    assert normalized["vacancies"] == "28"
    assert normalized["official_application_url"] is None
    assert is_indexable_job(normalized) is False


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
