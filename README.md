# site-autopilot

Cloud automation for Ahmed's sites that runs on GitHub Actions — **PC off, Grok off, still runs.**
It does not write articles itself; it watches, gates and accelerates the content that the
generators in [Dreamint99/AutoBlog](https://github.com/Dreamint99/AutoBlog) already publish on schedule.

```
 ┌──────────────── CONTENT LAYER (Dreamint99/AutoBlog, master, cron) ────────────────┐
 │ probashi-drip.yml   3 Bengali posts/day → probashiinfo.com (WordPress REST)        │
 │ autoblog-drip.yml   daily → D1 → countly / ninetymins / infkey / visapoint / gcc   │
 │ fx-report, bmet-report, visa-check-batch, banglatimeline-news (COB news),          │
 │ content-update (refresh stale), hot-article, aim-news, cricket-feed, gsc-pull ...  │
 │ Built-in gates: grounding (Serper/Wikipedia), near-duplicate reject, 900-word      │
 │ floor, language/stale-date checks (generator/modules/pipeline.py)                  │
 └───────────────────────────────┬────────────────────────────────────────────────────┘
                                 │ new URLs appear in each site's sitemap
 ┌──────────────── THIS REPO (Dreamint99/site-autopilot, cron) ───────────────────────┐
 │ monitor.py         16 sites: homepage 200, title, noindex, GA tag, robots, sitemap │
 │ watch_autoblog.py  failed/stopped generator workflows; "dedupe-only" vs real error │
 │ indexnow_sync.py   sitemap diff → QUALITY GATE → IndexNow (Bing/Yandex/Seznam…)    │
 │ alerts.py          one GitHub issue per problem (GitHub e-mails the owner),        │
 │                    auto-closed when fixed; run summary in the Actions tab          │
 └────────────────────────────────────────────────────────────────────────────────────┘
```

See **[RUNBOOK.md](RUNBOOK.md)** for schedules, secrets, pause and rollback.
