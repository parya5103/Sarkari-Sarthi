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


def test_sarkari_listing_page_explicitly_allows_ads_for_live_job_content():
    root = Path(__file__).resolve().parents[1]
    homepage = (root / "index.html").read_text(encoding="utf-8")
    ads_script = (root / "assets" / "js" / "ads.js").read_text(encoding="utf-8")

    assert '<body data-ads-eligible="true">' in homepage
    assert "adsbygoogle.js?client=" not in homepage
    assert 'getAttribute("data-ads-eligible") !== "true"' in ads_script
    assert 'document.createElement("script")' in ads_script


def test_listing_ads_wait_for_real_job_cards_and_hide_on_empty_results():
    root = Path(__file__).resolve().parents[1]
    ads_script = (root / "assets" / "js" / "ads.js").read_text(encoding="utf-8")

    assert 'document.querySelector("#jobsGrid")' in ads_script
    assert 'grid.querySelector(".job-card .trust-official")' in ads_script
    assert 'new MutationObserver' in ads_script
    assert 'slots[i].setAttribute("hidden", "hidden")' in ads_script


def test_listing_ads_require_an_official_verification_chip():
    root = Path(__file__).resolve().parents[1]
    ads_script = (root / "assets" / "js" / "ads.js").read_text(encoding="utf-8")
    assert 'grid.querySelector(".job-card .trust-official")' in ads_script
    assert 'data-static-fallback' in (root / "index.html").read_text(encoding="utf-8")
    frontend_script = (root / "script.js").read_text(encoding="utf-8")
    assert "static-fallback-warning" in frontend_script
    assert "verified snapshot remains visible" in frontend_script
