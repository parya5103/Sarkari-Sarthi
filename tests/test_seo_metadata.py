"""SEO metadata regression tests for the Sarkari Sarthi portal."""
from pathlib import Path
from detail_pages import render_detail_page


def test_homepage_targets_supported_job_searches_without_keyword_stuffing():
    html = Path("index.html").read_text(encoding="utf-8")
    title = html.split("<title>", 1)[1].split("</title>", 1)[0]
    description = html.split('<meta name="description" content="', 1)[1].split('"', 1)[0]
    assert len(title) <= 60
    assert 70 <= len(description) <= 160
    assert "government jobs" in title.lower()
    assert "sarkari naukri" in html.lower()
    assert 'name="keywords"' not in html.lower()
    assert "admit card" not in description.lower()
    assert "examination results" not in description.lower()
    for category in ("Medical", "Engineering", "Administrative"):
        assert f'value="{category}"' in html
        assert f'data-category="{category}"' in html
    assert "verification status" in html.lower()
    assert "collected from official sources" not in html.lower()


def test_homepage_has_original_verification_guidance_and_guide_link():
    html = Path("index.html").read_text(encoding="utf-8")
    assert "How to verify a government job listing" in html
    assert "Official source" in html
    assert "Secondary source" in html
    assert "Needs review" in html
    assert 'href="verification-guide.html"' in html
    guide = Path("verification-guide.html").read_text(encoding="utf-8")
    assert "How to verify a government job notification in India" in guide
    assert "Never pay an individual or unrelated website" in guide
    assert "not a government website" in guide


def test_generated_job_page_has_concise_metadata_and_full_visible_title():
    full_title = "A Very Long Government Recruitment Notification Title With Several Extra Words"
    job = {"id":"seo_test_001","title":full_title,"description":"Government recruitment notification with eligibility, dates, vacancies, and official source information. " * 3,"category":"General","status":"active","verification_status":"secondary_source_only","source":"Example recruitment source"}
    html = render_detail_page(job, [])
    title = html.split("<title>", 1)[1].split("</title>", 1)[0]
    description = html.split('<meta name="description" content="', 1)[1].split('"', 1)[0]
    assert len(title) <= 60
    assert 70 <= len(description) <= 140
    assert "<h1>" + full_title + "</h1>" in html
    assert "Sarkari Sarthi" in title


def test_sarkari_listing_page_is_ad_free_because_job_data_is_automated():
    root = Path(__file__).resolve().parents[1]
    homepage = (root / "index.html").read_text(encoding="utf-8")
    assert "data-ads-eligible=" not in homepage
    assert "data-ad-slot=" not in homepage
    assert "adsbygoogle" not in homepage
    assert "assets/js/ads.js" not in homepage


def test_generated_job_detail_templates_are_ad_free():
    root = Path(__file__).resolve().parents[1]
    template = (root / "detail_pages.py").read_text(encoding="utf-8")
    assert "data-ads-eligible" not in template
    assert "data-ad-slot" not in template
    assert "adsbygoogle" not in template
    assert "assets/js/ads.js" not in template


def test_optional_ads_module_has_no_active_slots_and_fails_closed():
    root = Path(__file__).resolve().parents[1]
    ads_script = (root / "assets" / "js" / "ads.js").read_text(encoding="utf-8")
    assert "slots: {}" in ads_script
    assert "Object.keys(CONFIG.slots)" in ads_script
    assert "if (!CONFIG.cmpReady) return false;" in ads_script
