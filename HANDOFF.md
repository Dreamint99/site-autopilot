# Site autopilot — handoff (7 Dec 2026)

Live repo: https://github.com/Dreamint99/site-autopilot
Workflow: https://github.com/Dreamint99/site-autopilot/actions/workflows/autopilot.yml
First cloud run (workflow_dispatch): https://github.com/Dreamint99/site-autopilot/actions/runs/47727463415 — success, 4m31s, Europe/Budapest 02:12–02:16.

Schedule (Europe/Budapest, UTC+1):
- Full run (health + generator watch + quality gate + IndexNow): 05:20 and 17:20 daily
- Health + generator watch: every 3 hours at :50 (02:50, 05:50, 08:50, 11:50, 14:50, 17:50, 20:50, 23:50)

Pause: repo variable `AUTOPILOT_PAUSED=true`. Dry-run: `AUTOPILOT_DRY_RUN=true`. See RUNBOOK.md.

First cloud IndexNow submits (all HTTP 200): coloursofbangladesh 150 (1399 carried), gccguide 62, aiuniversitybd 150 (194 carried), dreamintcs 18, ninetymins 39, moneybag 4. ninetymins quality-gate rejects are mostly thin highlight pages.

A follow-up commit stops false "missing GA" alerts when GitHub-hosted runners hit a Cloudflare interstitial. The next scheduled health check should auto-close those `[site]` issues if the homepage itself is fine.

Do not change AutoBlog master or raise the 500-article caps from this repo.
