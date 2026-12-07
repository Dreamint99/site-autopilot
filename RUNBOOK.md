# RUNBOOK — site-autopilot

Owner: Ahmed (Dreamint99). Built 7 Dec 2026. Times below are UTC (Budapest = UTC+1).

## What runs, when
| Schedule (UTC) | Steps |
|---|---|
| 04:20 and 16:20 daily | health check → generator watch → quality gate + IndexNow → alerts → commit `state/` |
| every 3 h at :50 | health check → generator watch → alerts |
| manual (Actions → Run workflow) | `mode=full|health`, `dry_run=true|false` |

## Quality gate (scripts/indexnow_sync.py → `gate()`)
A new or updated sitemap URL is sent to IndexNow **only if**: HTTP 200, not `noindex`, has a
`<title>`, canonical is itself, ≥ 200 words of body text, and its title is not a duplicate of
another URL in the same run. Max 150 URLs checked and 500 submitted per site per run; the rest
are carried to the next run (`state/pending_<domain>.json`). Failing URLs are never submitted; if
more than half of a site's new URLs fail, an `[quality]` issue is opened listing them.
The gate cannot set `noindex` on a live page itself (that needs CMS/D1 write access — see "Gaps").

Sites with IndexNow here (key file verified live at `https://<domain>/<key>.txt`):
coloursofbangladesh, gccguide, aiuniversitybd, dreamintcs, ninetymins, findsoul, dreamithq,
masum.dreamithq, qount, moneybag.mydreamit.dev. makercrown is skipped (its own accolo job pings).
probashiinfo, visapoint, countly, infkey, buddysocial have **no hosted key yet** — host
`https://<domain>/<key>.txt`, then add `indexnow_key` + `"indexnow": true` in `sites.json`.
Buddy: `exclude_paths` keeps any private/teen/Moments/chat/Vault paths out even if they leak into a sitemap.

## Alerts
GitHub issues labelled `autopilot-alert` in this repo. Titles: `[site] <domain>`,
`[generator] …`, `[indexnow] …`, `[quality] …`, `[sitemap] …`. Updated while the problem lasts
(with a comment), closed automatically when a later run no longer sees it.
`dedupe-only` generator failures (the AutoBlog drip rejected near-duplicates and published
nothing for a site) are reported in the run summary but do not open an issue.

## Secrets / variables (names only)
| Name | Where | Needed for |
|---|---|---|
| `GITHUB_TOKEN` | automatic | issues, committing state, reading AutoBlog runs/logs |
| `AUTOPILOT_PAUSED` | repo **variable** | `true` = every run is skipped (kill switch) |
| `AUTOPILOT_DRY_RUN` | repo **variable** | `true` = no IndexNow submit, no issues, no state commit |
No API keys are stored here. IndexNow keys in `sites.json` are public by design (served on each site).

Content layer secrets live in Dreamint99/AutoBlog (names): OPENROUTER_API_KEY, GEMINI_API_KEY,
GROQ_API_KEY, CEREBRAS_API_KEY, MISTRAL_API_KEY, DEEPSEEK_API_KEY, DEEPSEEK_MODEL, SERPER_API_KEY,
PIXABAY_API_KEY, PROBASHIINFO_WP_URL/USER/APP_PASSWORD, CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID,
BING_WEBMASTER_API_KEY, VERCEL_TOKEN, HF_TOKEN, …

## Pause / resume
- Pause: Settings → Secrets and variables → Actions → Variables → `AUTOPILOT_PAUSED` = `true`
  (or `gh workflow disable autopilot.yml -R Dreamint99/site-autopilot`).
- Resume: delete the variable / `gh workflow enable autopilot.yml -R Dreamint99/site-autopilot`.
- Pause the **content** generators: in Dreamint99/AutoBlog → Actions → pick the workflow → Disable.

## Rollback
This repo only reads sites and pings IndexNow; it changes nothing on any site. To undo:
disable the workflow (above). IndexNow submissions cannot be "unsent" and are harmless.
To reset a site's baseline delete `state/sitemap_<domain>.json` (next run treats only URLs
modified in the last 3 days as new).

## Gaps (not automated yet — need access)
- aiuniversitybd, dreamintcs, buddysocial, findsoul, qount, moneybag: no content generator.
- visapoint (`walvi`) and countly drips are near the per-site cap of 500 articles in
  `autoblog-drip.yml` (`python drip.py all "$N" 500`), so the drip increasingly publishes nothing.
- Auto-`noindex` of failing pages needs write access (WP app password / D1) in this repo.
