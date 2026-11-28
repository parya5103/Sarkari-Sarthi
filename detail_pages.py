"""Static job detail pages + sitemap (master plan Phase 5).

The listing page stays JavaScript-driven, but every job also gets a
static prerendered HTML page at job/<id>/index.html with:
- stable readable URL: /sarkari-sarthi/job/<id>/
- unique title and meta description
- canonical URL
- breadcrumb navigation
- official notification/application links when verified
- source attribution and last-verified date
- related jobs in the same category
- labelled inactive ad area (activated only with a real slot ID)

JobPosting JSON-LD is built ONLY from verified fields. Unknown
fields (salary, location, organization, dates) are omitted from the
JSON-LD, never invented. Jobs without a verified last date get no
validThrough entry at all. Expired and cancelled jobs get NO
JobPosting JSON-LD at all: publishing rich results for closed
vacancies would mislead search engines, and they are excluded from
the sitemap as well.

The root sitemap.xml lists the homepage and every generated detail
page of a non-expired, non-cancelled job with an honest lastmod (the
job's last_verified timestamp).
"""
import html
import json
import logging
import os
import re
from urllib.parse import urlparse
from datetime import date, datetime

from job_schema import parse_date
from storage import is_valid_job_id

logger = logging.getLogger(__name__)

BASE_URL = 'https://gogocompany.in/sarkari-sarthi'
DETAIL_DIR = 'job'
SITEMAP_FILE = 'sitemap.xml'
NOT_SPECIFIED = 'Not specified in official notification'
MAX_RELATED = 5
EMPLOYMENT_TYPES = {'FULL_TIME', 'PART_TIME', 'CONTRACTOR', 'TEMPORARY', 'INTERN', 'VOLUNTEER', 'PER_DIEM', 'OTHER'}

# Lifecycle states that must never appear in the sitemap or carry
# JobPosting rich-result data.
CLOSED_STATUSES = ('expired', 'cancelled')

# Phase 3: honest source-of-information labels, shown as a chip next
# to the job title. Values mirror VERIFICATION_LABELS in script.js;
# unknown statuses get no chip (nothing is invented).
TRUST_LABELS = {
    'official_verified': ('trust-official', 'Official source'),
    'official_link_pending': ('trust-pending', 'Official link pending'),
    'secondary_source_only': ('trust-secondary', 'Secondary source'),
    'needs_review': ('trust-review', 'Needs review'),
}


def detail_url(job_id):
    return BASE_URL + '/job/' + job_id + '/'


def is_indexable_detail_job(job):
    """Conservative detail-page gate aligned with GoGo's central SEO policy."""
    if str(job.get('status') or '').strip().lower() != 'active':
        return False
    if str(job.get('verification_status') or '').strip().lower() != 'official_verified':
        return False
    if not str(job.get('job_title') or job.get('title') or '').strip():
        return False
    employment_type = str(job.get('employment_type') or '').strip().upper()
    if employment_type not in EMPLOYMENT_TYPES:
        return False
    if job.get('description_complete') is not True:
        return False

    description = str(job.get('description') or '').strip()
    if len(description) < 200:
        return False

    dates = job.get('important_dates') or {}
    last_date = parse_date(dates.get('last_date') or job.get('last_date'))
    valid_through = parse_date(job.get('valid_through') or job.get('validThrough'))
    published_date = parse_date(job.get('published_date') or job.get('datePosted'))
    today = date.today()
    if not published_date or published_date > today:
        return False
    if not last_date or last_date < today:
        return False
    if not valid_through or valid_through != last_date:
        return False

    try:
        if int(job.get('vacancies') or 0) < 1:
            return False
    except (TypeError, ValueError):
        return False
    if not str(job.get('organization') or '').strip():
        return False
    if not str(job.get('qualification') or job.get('minimum_qualification') or '').strip():
        return False
    location = job.get('location') or job.get('district')
    if not location or not str(location).strip():
        return False

    for field in ('official_notification_url', 'official_application_url'):
        parsed = urlparse(str(job.get(field) or '').strip())
        if parsed.scheme != 'https' or not parsed.netloc:
            return False

    evidence = (
        job.get('qualification'),
        job.get('age_limit'),
        job.get('salary') or job.get('pay_scale'),
        dates.get('last_date'),
        job.get('application_fee'),
        job.get('selection_process'),
        job.get('advertisement_no'),
        job.get('official_notification_url'),
    )
    return sum(bool(value and str(value).strip()) for value in evidence) >= 4


def _esc(value):
    return html.escape(str(value), quote=True)


def _location_text(location):
    if isinstance(location, dict):
        parts = [
            location.get('addressLocality'),
            location.get('addressRegion'),
        ]
        country = location.get('addressCountry')
        if str(country or '').upper() == 'IN':
            country = 'India'
        parts.append(country)
        return ', '.join(str(part).strip() for part in parts if part)
    return str(location or '').strip()


def _iso_date(value):
    parsed = parse_date(value)
    return parsed.strftime('%Y-%m-%d') if parsed else None


def _valid_through(job, last_iso):
    """Use an explicitly verified application closing time when supplied.

    Date-only deadlines remain date-only in the visible page and use the
    existing end-of-day fallback. Timezone-aware values are emitted only
    when the source explicitly identifies IST, UTC or GMT.
    """
    dates = job.get('important_dates') or {}
    raw = dates.get('application_end_time') or job.get('application_end_time')
    if not raw:
        return last_iso + 'T23:59:59'
    match = re.fullmatch(
        r'(\d{1,2}):(\d{2})\s*(AM|PM)\s*(IST|UTC|GMT)',
        str(raw).strip(),
        re.I,
    )
    if not match:
        return last_iso + 'T23:59:59'
    hour, minute = int(match.group(1)), int(match.group(2))
    if not (1 <= hour <= 12 and 0 <= minute <= 59):
        return last_iso + 'T23:59:59'
    period = match.group(3).upper()
    zone = match.group(4).upper()
    if period == 'AM':
        hour = 0 if hour == 12 else hour
    else:
        hour = 12 if hour == 12 else hour + 12
    offset = '+05:30' if zone == 'IST' else '+00:00'
    return f'{last_iso}T{hour:02d}:{minute:02d}:00{offset}'


def job_posting_jsonld(job, page_url):
    """Return Google JobPosting markup only when the vacancy is complete.

    Closed jobs, secondary-only records, and records missing Google's
    required datePosted/jobLocation data or a verified application route
    remain ordinary indexable information pages, but are not advertised
    as eligible job rich results.
    """
    status = str(job.get('status') or '').lower()
    if status in CLOSED_STATUSES:
        return None
    if str(job.get('verification_status') or '').lower() != 'official_verified':
        return None

    title = str(job.get('title') or '').strip()
    description = str(job.get('description') or '').strip()
    published_iso = _iso_date(job.get('published_date'))
    organization = str(job.get('organization') or '').strip()
    location = job.get('location')
    has_apply_route = bool(job.get('official_application_url') or
                           job.get('official_notification_url'))
    if (not title or not description or not published_iso or not organization
            or not isinstance(location, dict)
            or not str(location.get('addressCountry') or '').strip()
            or not has_apply_route):
        return None

    address = {
        '@type': 'PostalAddress',
        'addressCountry': str(location['addressCountry']).strip(),
    }
    for key in ('streetAddress', 'addressLocality', 'addressRegion', 'postalCode'):
        value = location.get(key)
        if value:
            address[key] = str(value).strip()

    data = {
        '@context': 'https://schema.org',
        '@type': 'JobPosting',
        'title': title,
        'description': description,
        'datePosted': published_iso,
        'hiringOrganization': {
            '@type': 'Organization',
            'name': organization,
        },
        'jobLocation': {
            '@type': 'Place',
            'address': address,
        },
        'url': page_url,
        'identifier': {'@type': 'PropertyValue', 'value': job.get('id')},
    }
    dates = job.get('important_dates') or {}
    last_iso = _iso_date(dates.get('last_date') or job.get('last_date'))
    if last_iso:
        data['validThrough'] = _valid_through(job, last_iso)
    # directApply is deliberately opt-in: an external application URL alone
    # does not prove that the posting offers a direct-apply experience.
    if job.get('direct_apply') is True:
        data['directApply'] = True
    return data


def _info_row(label, value, escape_value=True):
    shown = _esc(value) if escape_value else value
    return '<tr><th scope="row">' + label + '</th><td>' + shown + '</td></tr>'


def render_detail_page(job, related):
    """Return the full HTML string for one job detail page."""
    job_id = job['id']
    page_url = detail_url(job_id)
    dates = job.get('important_dates') or {}
    title_source = str(job.get('title') or 'Government Job Notification')
    title = _esc(title_source)
    meta_title_source = title_source[:42].rstrip()
    if len(title_source) > 42:
        meta_title_source += '…'
    meta_title = _esc(meta_title_source)
    org = job.get('organization')
    status = str(job.get('status') or 'active').lower()

    meta_source = str(job.get('description') or title_source or 'Government job notification.').strip()
    if len(meta_source) < 70:
        meta_source = title_source + '. ' + meta_source + ' Check the original notice for full details.'
    if len(meta_source) > 137:
        meta_source = meta_source[:136].rstrip() + '…'
    meta_desc = _esc(meta_source)

    ld = job_posting_jsonld(job, page_url)
    ld_block = ''
    if ld:
        # JSON unicode-escape < > & so untrusted job text can never
        # close the JSON-LD script element early (script injection).
        ld_json = json.dumps(ld, ensure_ascii=False)
        ld_json = (ld_json.replace('<', chr(92) + 'u003c')
                          .replace('>', chr(92) + 'u003e')
                          .replace('&', chr(92) + 'u0026'))
        ld_block = ('<script type="application/ld+json">' +
                    ld_json +
                    '</script>')

    status_banner = ''
    if status == 'cancelled':
        status_banner = ('<div class="job-status-banner status-cancelled">This recruitment has been '
                         'marked cancelled. Verify on the official website before relying on it.</div>')
    elif status == 'expired':
        status_banner = ('<div class="job-status-banner status-expired">The last application date for this '
                         'vacancy has passed. It is kept for reference only and is no longer open for '
                         'application.</div>')

    # Phase 3: verification trust chip (honest source-of-information
    # label). Only for known statuses; no invented labels.
    verification_chip = ''
    trust = TRUST_LABELS.get(str(job.get('verification_status') or '').lower())
    if trust:
        verification_chip = ('<p class="job-verification"><span class="trust-chip trust-' +
                             trust[0] + '" title="' + trust[1] + '">' + trust[1] +
                             '</span></p>')

    rows = []
    rows.append(_info_row('Organization', org or NOT_SPECIFIED))
    if job.get('department'):
        rows.append(_info_row('Department', job['department']))
    rows.append(_info_row('Category', job.get('category') or 'General'))
    if job.get('vacancies'):
        rows.append(_info_row('Vacancies', job['vacancies']))
    if job.get('location'):
        rows.append(_info_row('Job Location', _location_text(job['location'])))
    if job.get('qualification'):
        rows.append(_info_row('Qualification', job['qualification']))
    if job.get('salary') or job.get('pay_scale'):
        rows.append(_info_row('Pay Scale', job.get('salary') or job.get('pay_scale')))
    if job.get('application_fee'):
        rows.append(_info_row('Application Fee', job['application_fee']))
    if job.get('selection_process'):
        rows.append(_info_row('Selection Process', job['selection_process']))
    employment_type = str(job.get('employment_type') or '').strip()
    if employment_type:
        employment_label = NOT_SPECIFIED if employment_type.upper() == 'OTHER' else employment_type.replace('_', ' ').title()
        rows.append(_info_row('Employment Type', employment_label))
    if job.get('age_limit'):
        rows.append(_info_row('Age Limit', job['age_limit']))
    last_date_value = dates.get('last_date') or job.get('last_date') or NOT_SPECIFIED
    last_date_time = dates.get('application_end_time') or job.get('application_end_time')
    if last_date_time and last_date_value != NOT_SPECIFIED:
        last_date_value = str(last_date_value) + ' (' + str(last_date_time) + ')'
    rows.append(_info_row('Last Date', last_date_value))
    if dates.get('application_start_date') or job.get('application_start_date'):
        rows.append(_info_row('Application Start Date',
                              dates.get('application_start_date') or job.get('application_start_date')))
    if dates.get('exam_date'):
        rows.append(_info_row('Exam Date', dates['exam_date']))
    if job.get('published_date'):
        rows.append(_info_row('Published', job['published_date']))
    rows.append(_info_row('Advertisement No', job.get('advertisement_no') or NOT_SPECIFIED))
    info_table = chr(10).join(rows)

    links = []
    if job.get('official_notification_url'):
        links.append('<a class="detail-link" href="' + _esc(job['official_notification_url']) +
                     '" target="_blank" rel="noopener noreferrer">Official Notification</a>')
    if job.get('official_application_url'):
        links.append('<a class="detail-link" href="' + _esc(job['official_application_url']) +
                     '" target="_blank" rel="noopener noreferrer">Official Application Page</a>')
    source_url = job.get('original_source_url') or job.get('url')
    if source_url:
        links.append('<a class="detail-link secondary" href="' + _esc(source_url) +
                     '" target="_blank" rel="noopener noreferrer">Original Source Page</a>')
    links_block = chr(10).join(links)

    last_verified = str(job.get('last_verified') or '')
    verified_line = 'Last verified: ' + _esc(last_verified[:10]) if last_verified else 'Last verified: unknown'
    source_line = _esc(job.get('source') or 'unknown source')

    related_items = []
    for rel in related:
        # Defensive filtering (write_detail_pages also filters):
        # related links never show expired or cancelled vacancies,
        # and only same-category jobs are related to this one.
        if not isinstance(rel, dict) or rel.get('id') == job_id:
            continue
        if rel.get('category') != job.get('category'):
            continue
        if str(rel.get('status') or 'active').lower() in CLOSED_STATUSES:
            continue
        related_items.append('<li><a href="' + detail_url(rel['id']) + '">' +
                              _esc(rel.get('title') or rel['id']) + '</a></li>')
    related_block = ''
    if related_items:
        related_block = ('<section class="related-jobs"><h2>Related Government Jobs</h2><ul>' +
                         chr(10).join(related_items) + '</ul></section>')

    page = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>''' + meta_title + ''' | Sarkari Sarthi</title>
<meta name="description" content="''' + meta_desc + '''">
<link rel="canonical" href="''' + page_url + '''">
<meta name="robots" content="''' + ('index,follow' if is_indexable_detail_job(job) else 'noindex,follow') + '''">
<link rel="stylesheet" href="/sarkari-sarthi/style.css">
<link rel="stylesheet" href="/sarkari-sarthi/assets/css/ads.css">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2895136878543415" crossorigin="anonymous"></script>
''' + ld_block + '''
</head>
<body class="dark-mode">
<header class="header">
<nav class="navbar"><div class="nav-container">
<div class="nav-logo"><a href="/sarkari-sarthi/" style="text-decoration:none;color:inherit;">
<img src="/sarkari-sarthi/ai-powered-icon.png" alt="Sarkari Sarthi logo" class="logo-icon">
<span class="logo-text">Sarkari Sarthi</span></a></div>
</div></nav>
</header>
<main class="container detail-page">
<nav class="breadcrumb" aria-label="Breadcrumb">
<a href="/sarkari-sarthi/">Home</a> &gt;
<a href="/sarkari-sarthi/#jobs">Government Jobs</a> &gt;
<span>''' + title + '''</span>
</nav>
''' + status_banner + '''
<article class="job-detail">
<h1>''' + title + '''</h1>
''' + verification_chip + '''
<table class="job-info-table">
''' + info_table + '''
</table>
<section class="job-description">
<h2>Notification Details</h2>
<p>''' + _esc(job.get('description') or 'No description available.') + '''</p>
</section>
<div class="job-links">
''' + links_block + '''
</div>
<p class="job-source">Source: ''' + source_line + '''. ''' + verified_line + '''.</p>
<p class="job-disclaimer">Sarkari Sarthi is an independent information portal, not a government
website. Always verify details on the official notification before applying.</p>
</article>
<aside class="ad-slot" data-ad-slot="sarkari-detail-bottom" hidden aria-label="Advertisement">
<p class="ad-label">Advertisement</p>
<ins class="adsbygoogle" style="display:block"></ins>
</aside>
''' + related_block + '''
</main>
<script src="/sarkari-sarthi/assets/js/ads.js"></script>
</body>
</html>'''
    return page


def _remove_orphan_detail_dirs(detail_root, active_ids):
    """Delete job/<id>/ directories whose id left the manifest.

    Containment-checked: only directories physically inside
    detail_root are ever removed.
    """
    if not os.path.isdir(detail_root):
        return 0
    import shutil
    removed = 0
    root_abs = os.path.abspath(detail_root)
    for name in os.listdir(detail_root):
        path = os.path.join(detail_root, name)
        if name in active_ids or not os.path.isdir(path):
            continue
        resolved = os.path.realpath(path)
        if not resolved.startswith(root_abs + os.sep):
            logger.warning('Skipping suspicious detail dir outside root: %s', name)
            continue
        shutil.rmtree(path)
        removed += 1
    return removed


def write_detail_pages(jobs, out_root='.'):
    """Write job/<id>/index.html for every safe job id + sitemap.xml.

    Returns the number of pages written. Invalid job ids are skipped
    (never written, never traversed). Failures are logged and do not
    raise: the data pipeline result is unaffected.
    """
    detail_root = os.path.join(out_root, DETAIL_DIR)
    os.makedirs(detail_root, exist_ok=True)

    safe_jobs = []
    seen = set()
    for job in jobs:
        if not isinstance(job, dict):
            continue
        job_id = job.get('id')
        if not is_valid_job_id(job_id) or job_id in seen:
            continue
        seen.add(job_id)
        safe_jobs.append(job)

    written = 0
    for job in safe_jobs:
        related = [
            rel for rel in safe_jobs
            if rel['id'] != job['id']
            and rel.get('category') == job.get('category')
            and str(rel.get('status') or 'active').lower() not in CLOSED_STATUSES
        ][:MAX_RELATED]
        try:
            page = render_detail_page(job, related)
            page_dir = os.path.join(detail_root, job['id'])
            os.makedirs(page_dir, exist_ok=True)
            with open(os.path.join(page_dir, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(page)
            written += 1
        except Exception as e:
            logger.error('Failed to render detail page for %s: %s', job.get('id'), e)

    removed = _remove_orphan_detail_dirs(detail_root, seen)
    if removed:
        logger.info('Removed %d stale job detail directory/directories.', removed)

    _write_sitemap(safe_jobs, out_root)
    logger.info('Job detail pages written: %d', written)
    return written


def _write_sitemap(jobs, out_root='.'):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>']
    lines.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')

    def url_entry(loc, lastmod):
        if lastmod:
            return ('<url><loc>' + loc + '</loc><lastmod>' + str(lastmod)[:10] +
                    '</lastmod></url>')
        return '<url><loc>' + loc + '</loc></url>'

    lines.append(url_entry(BASE_URL + '/', ''))
    static_guides = (
        ('verification-guide.html', True),
        ('mp-government-jobs.html', False),
    )
    for filename, include_when_missing in static_guides:
        guide_path = os.path.join(out_root, filename)
        guide_lastmod = ''
        try:
            with open(guide_path, encoding='utf-8') as guide_file:
                guide_html = guide_file.read()
            updated_match = re.search(
                r'\bUpdated\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})\b',
                guide_html,
                re.I,
            )
            if updated_match:
                try:
                    guide_lastmod = datetime.strptime(
                        updated_match.group(1), '%d %B %Y'
                    ).date().isoformat()
                except ValueError:
                    logger.warning('Could not parse %s Updated date', filename)
            lines.append(url_entry(BASE_URL + '/' + filename, guide_lastmod))
        except OSError:
            if include_when_missing:
                logger.warning('Verification guide missing; omitting its sitemap lastmod')
                lines.append(url_entry(BASE_URL + '/' + filename, ''))
    for job in jobs:
        # Only substantial records with an official source and enough
        # concrete recruitment facts belong in search and the sitemap.
        if not is_indexable_detail_job(job):
            continue
        verified = job.get('last_verified') or ''
        lines.append(url_entry(detail_url(job['id']), verified))
    lines.append('</urlset>')
    sitemap_path = os.path.join(out_root, SITEMAP_FILE)
    with open(sitemap_path, 'w', encoding='utf-8') as f:
        f.write(chr(10).join(lines))
