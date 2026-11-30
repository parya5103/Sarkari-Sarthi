import json
import pytest
import storage
from fetch_jobs import extract_trending_skills, _deduplicate_manifest_by_id, _index_existing_jobs

def test_extract_trending_skills_empty_or_none():
    """Test with empty string or None."""
    assert extract_trending_skills("") == []
    assert extract_trending_skills(None) == []

def test_extract_trending_skills_no_match():
    """Test with text containing no keywords."""
    text = "This is a random text about gardening and cooking."
    assert extract_trending_skills(text) == []

def test_extract_trending_skills_single_match():
    """Test with a single keyword match."""
    text = "We are looking for a Python developer."
    assert extract_trending_skills(text) == ["Python"]

def test_extract_trending_skills_multiple_matches():
    """Test with multiple keyword matches."""
    text = "Required skills: Python, Java, and SQL."
    result = extract_trending_skills(text)
    assert sorted(result) == sorted(["Python", "Java", "Sql"])

def test_extract_trending_skills_case_insensitivity():
    """Test case insensitivity."""
    text = "python, JAVA, sQl"
    result = extract_trending_skills(text)
    assert sorted(result) == sorted(["Python", "Java", "Sql"])

def test_extract_trending_skills_multi_word_match():
    """Test multi-word keyword match."""
    text = "He has great communication skills."
    assert extract_trending_skills(text) == ["Communication Skills"]

def test_extract_trending_skills_uniqueness():
    """Test that duplicate keywords in text result in unique skills list."""
    text = "Python and more Python with some python."
    assert extract_trending_skills(text) == ["Python"]

def test_extract_trending_skills_mixed_content():
    """Test text with various skills including multi-word and overlapping."""
    text = """
    We need a candidate with Cloud experience, specifically AWS or Azure.
    Strong Communication Skills and leadership are must-haves.
    Knowledge of Artificial Intelligence and Machine Learning is a plus.
    """
    result = extract_trending_skills(text)
    expected = ["Cloud", "Aws", "Azure", "Communication Skills", "Leadership", "Artificial Intelligence", "Machine Learning"]
    assert sorted(result) == sorted(expected)

def test_extract_trending_skills_additional_skills():
    """Test more specific skills to cover edge cases"""
    text = "looking for devops, automation, and project management with agile methodologies like scrum"
    result = extract_trending_skills(text)
    expected = ["Devops", "Automation", "Project Management", "Agile", "Scrum"]
    assert sorted(result) == sorted(expected)

def test_extract_trending_skills_special_characters():
    """Test skills mixed with special characters."""
    text = "Skills required: C++, C#, Java! And maybe some SQL..."
    result = extract_trending_skills(text)
    expected = ["Java", "Sql"]
    assert sorted(result) == sorted(expected)


def test_manifest_deduplication_prefers_official_record_and_keeps_source_attribution():
    job_id = "b379a4216642ed20155ffecdfb64f61e"
    official = {
        "id": job_id,
        "title": "CSIR-IGIB Technician Recruitment 2026 – 8 RAC & MLT Posts",
        "source": "recruitment.igib.res.in",
        "url": "https://recruitment.igib.res.in/announcements/official",
        "official_notification_url": "https://www.igib.res.in/adv/Technician_1_Final_Advertisement.pdf",
        "official_application_url": "https://recruitment.igib.res.in/",
        "verification_status": "official_verified",
        "description_complete": True,
        "description": "Official notification details " * 20,
        "published_date": "29-11-2026",
        "valid_through": "20-12-2026",
        "important_dates": {"last_date": "20-12-2026"},
        "vacancies": 8,
        "organization": "CSIR-IGIB",
        "location": {"addressCountry": "IN"},
        "employment_type": "FULL_TIME",
    }
    secondary = {
        "id": job_id,
        "title": "CSIR IGIB scraped listing",
        "source": "allgovernmentjobs.in",
        "url": "https://allgovernmentjobs.in/csir-igib/45683",
        "verification_status": "secondary_source_only",
        "description_complete": False,
        "description": "Short aggregator excerpt.",
        "important_dates": {"last_date": "25-12-2026"},
    }

    deduped, duplicates, changed = _deduplicate_manifest_by_id(
        [official, secondary], now="2026-11-30T11:00:00"
    )

    assert duplicates == 1
    assert len(deduped) == 1
    assert deduped[0]["title"] == official["title"]
    assert deduped[0]["verification_status"] == "official_verified"
    assert deduped[0]["important_dates"]["last_date"] == "20-12-2026"
    assert {"source": secondary["source"], "url": secondary["url"]} in deduped[0]["source_refs"]
    assert len(changed) == 1
    assert changed[0]["id"] == job_id


def test_existing_job_index_includes_stable_ids():
    job = {"id": "csir_ra_02_2026", "url": "https://recruitment.csir.res.in/"}
    indexed = _index_existing_jobs([job])
    assert "csir_ra_02_2026" in indexed["ids"]
    assert indexed["by_id"]["csir_ra_02_2026"] == 0


def test_save_jobs_to_files_overwrites_stale_record(tmp_path, monkeypatch):
    job_dir = tmp_path / "jobs"
    monkeypatch.setattr(storage, "JOB_DIR", str(job_dir))
    record = {"id": "csir_ra_02_2026", "title": "Secondary title"}
    assert storage.save_jobs_to_files([record]) == 1

    record["title"] = "Official verified title"
    assert storage.save_jobs_to_files([record]) == 1

    saved = json.loads((job_dir / "csir_ra_02_2026.json").read_text(encoding="utf-8"))
    assert saved["title"] == "Official verified title"
