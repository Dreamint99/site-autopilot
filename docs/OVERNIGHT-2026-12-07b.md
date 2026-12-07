# Overnight 2026-12-07b (SE-27) — summary

## Search Console, last 28 days (7 Nov – 6 Dec 2026)
| Site | Impressions | Clicks | Note |
|---|---:|---:|---|
| probashiinfo.com | ~117,000 | ~3,770 | growing: 2,300 clicks last week vs 1,494 the week before |
| coloursofbangladesh.com | ~10,400 | ~230 | growing: 115 vs 58 clicks week over week; postcode/district pages at position 6–10 |
| aiuniversitybd.com | ~13,000/week | ~30/week | mostly airport-code queries ("orf") that don't match the page's intent |
| visapoint.net | 227 | 1 | not ranking yet (average position ~34) |
| countly.net | 146 | 0 | not ranking yet (average position ~31) |
| gccguide.com | 59 | 0 | not ranking yet |
| infkey.com | ~2/week | 0 | articles are noindexed by design |

Honest outlook: 20–30k monthly visitors per site next week is not reachable. probashiinfo is at roughly 10k clicks/month and climbing, and could get there in weeks if the trend holds. The Worker sites first need Google to index and trust them; no title tweak changes that within a week.

## What changed tonight
* **site-autopilot**: IndexNow is now on for visapoint, countly and infkey. The shared key `7cb730425493bd6250188aee25110d83` is live (HTTP 200) on all three. The quality gate skips the 15 visapoint paths noindexed at the edge (rule `vp_noindex_thin_20261207`).
* **AutoBlog**:
  * `boost-top.yml` runs weekly (Mon, apply, 30 articles). This is the weekly job that finds striking-distance Worker-site pages and refreshes their title, meta, quick answer, FAQ and links. probashiinfo already has its own weekly job, `probashi-ctr.yml` (Tue).
  * New `seo-weekly-report.yml` (Mon) writes `docs/reports/seo-weekly-<date>.md`.
  * Both run on GitHub Actions with the repo's existing secrets: no PC, no Grok.
* Topic seeding from real queries already exists: `gsc_pull.py` writes `demand_<site>.json` daily and `drip.py` uses it. The 7 Dec dedupe-to-update guard is in place.

## Not done (and why)
* The PC went offline mid-night. The box's GitHub token is read-only and the box cannot run wrangler with the deploy credentials. So:
  * no Worker deploys: hubs, related-post blocks and homepage UI were not shipped;
  * these commits wait as patches on the box (`/workspace/seo/se27/patches/`) until they can be pushed from the PC.
* probashiinfo titles: the top pages already carry query-matched titles from the 7 Dec override run.

## Rollback
Revert the commits, or set the repository variable `AUTOPILOT_PAUSED=true`. For IndexNow alone, set `"indexnow": false` for a domain in `sites.json`.

## SE-27 "do all" (05:18–05:45 Budapest)
- probashiinfo: Mauritius + Romania duplicates merged and 301'd (AutoBlog run 47749104999, artifact `se27-merge-backup-47749104999`). The keepers carry dated official figures.
- Hubs/related: already present on visapoint, countly and gccguide; infkey articles are noindex by design. No deploys.
- Homepage UI/CWV: no deploy (visapoint has no parity build for live 6e0d9cdb; countly basic signals fine; COB = banglatimeline Worker, skipped).
- ninetymins: empty sitemap-h2h removed from Search Console (no h2h pages exist; it was never in the index). Rollback: resubmit it.
