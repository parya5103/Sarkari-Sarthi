# Sarkari Sarthi daily source report

Run started: 2026-12-26T17:49:08

## Run totals

- archived expired: 0
- duplicates: 7
- expired now: 144
- merged: 0
- new jobs: 0
- raw candidates: 7
- rejected unsafe ids: 0

## Sources

| Source | Status | Duration | Found | New | Dup | Merged | Errors | Notes |
|---|---|---|---|---|---|---|---|---|
| allgovernmentjobs.in | ok | 4.34 | 7 |  |  |  |  |  |
| bharatsarkarijob.com | no-jobs | 4.09 | 0 |  |  |  |  | listing fetched but no vacancy links parsed |
| employmentnews.gov.in | parse-error |  | 0 |  |  |  | 1 | listing fetched but no parseable rows; check for an empty feed or markup change |
| www.freejobalert.com | no-jobs | 3.86 | 0 |  |  |  |  | listing fetched but no vacancy links parsed |
| www.fresherslive.com | fetch-failed | 8.81 | 0 |  |  |  |  | listing page unreachable or blocked |
| www.freshersnow.com | no-jobs | 5.84 | 0 |  |  |  |  | listing fetched but no vacancy links parsed |
| www.freshersworld.com | fetch-failed | 10.17 | 0 |  |  |  |  | listing page unreachable or blocked |
| www.jobriya.com | no-jobs | 4.26 | 0 |  |  |  |  | listing fetched but no vacancy links parsed |
| www.jobsarkari.com | fetch-failed | 3.28 | 0 |  |  |  |  | listing page unreachable or blocked |
| www.mysarkarinaukri.com | fetch-failed | 7.72 | 0 |  |  |  |  | listing page unreachable or blocked |
| www.rojgarresult.com | no-jobs | 4.35 | 0 |  |  |  |  | listing fetched but no vacancy links parsed |
| www.sarkari-naukri.info | fetch-failed | 11.46 | 0 |  |  |  |  | listing page unreachable or blocked |
| www.sarkariexam.com | no-jobs | 3.78 | 0 |  |  |  |  | listing fetched but no vacancy links parsed |
| www.sarkarinaukri.com | no-jobs | 3.68 | 0 |  |  |  |  | listing fetched but no vacancy links parsed |
| www.sarkarinaukridaily.in | no-jobs | 3.99 | 0 |  |  |  |  | listing fetched but no vacancy links parsed |

## Needs attention

- bharatsarkarijob.com: no-jobs
- employmentnews.gov.in: parse-error (parser errors: 1)
- www.freejobalert.com: no-jobs
- www.fresherslive.com: fetch-failed
- www.freshersnow.com: no-jobs
- www.freshersworld.com: fetch-failed
- www.jobriya.com: no-jobs
- www.jobsarkari.com: fetch-failed
- www.mysarkarinaukri.com: fetch-failed
- www.rojgarresult.com: no-jobs
- www.sarkari-naukri.info: fetch-failed
- www.sarkariexam.com: no-jobs
- www.sarkarinaukri.com: no-jobs
- www.sarkarinaukridaily.in: no-jobs

A source returning HTTP 200 with zero extracted jobs still appears above: extraction success is measured by parsed jobs, not by HTTP status alone.
