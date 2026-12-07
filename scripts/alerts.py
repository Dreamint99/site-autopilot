"""Turns out/*.json into GitHub issues in this repo (GitHub e-mails the repo owner on every new
issue/comment). One open issue per alert key; updated while the problem lasts, closed when it is gone.
Also writes out/summary.md (shown in the Actions run summary)."""
import json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, UA

REPO = os.environ.get("GITHUB_REPOSITORY", "")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
DRY = os.environ.get("AUTOPILOT_DRY_RUN") == "true" or not (REPO and TOKEN)
LABEL = "autopilot-alert"


def load(name, default):
    try:
        return json.load(open(os.path.join(ROOT, "out", name)))
    except Exception:
        return default


def gh(method, path, body=None):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": UA,
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        t = r.read()
    return json.loads(t) if t else {}


def build():
    alerts = {}
    for r in load("monitor.json", []):
        if r["problems"]:
            alerts[f"[site] {r['domain']}"] = "Health check problems:\n" + "\n".join(f"- {p}" for p in r["problems"])
    ab = load("autoblog.json", {})
    real = [f for f in ab.get("failures", []) if f["kind"] != "dedupe-only"]
    if real:
        alerts["[generator] AutoBlog workflow failures"] = "\n".join(
            f"- **{f['workflow']}** ({f['kind']}) {f['url']}\n  - " + "\n  - ".join(f["notes"]) for f in real)
    if ab.get("stale"):
        alerts["[generator] content workflow stopped"] = "\n".join(
            f"- **{s['workflow']}** last success {s['last_success']} (allowed {s['max_days']} d)" for s in ab["stale"])
    for r in load("indexnow.json", []):
        sub = r.get("submit", {}).get("status")
        if sub not in (None, "dry-run", 200, 202):
            alerts[f"[indexnow] {r['domain']} submit failed"] = f"IndexNow HTTP {sub}: {r['submit'].get('response','')}"
        if r["checked"] >= 5 and len(r["failed"]) / r["checked"] > 0.5:
            alerts[f"[quality] {r['domain']} new pages failing the gate"] = (
                f"{len(r['failed'])}/{r['checked']} new or updated URLs failed the quality gate and were NOT sent to IndexNow:\n"
                + "\n".join(f"- {x['url']} — {x['reason']}" for x in r["failed"][:30]))
        if r.get("sitemap_errors"):
            alerts[f"[sitemap] {r['domain']}"] = "\n".join(f"- {e}" for e in r["sitemap_errors"])
    return alerts


def summary(alerts):
    lines = ["# Site autopilot run", ""]
    for r in load("monitor.json", []):
        lines.append(f"- {'✅' if not r['problems'] else '❌'} {r['domain']} (home {r['homepage']})")
    lines += ["", "## IndexNow", "| site | sitemap URLs | new/updated | passed gate | failed | submit |", "|---|---|---|---|---|---|"]
    for r in load("indexnow.json", []):
        lines.append(f"| {r['domain']} | {r['sitemap_urls']} | {r['candidates']} | {r['passed']} | {len(r['failed'])} | {r['submit'].get('status')} |")
    ab = load("autoblog.json", {})
    lines += ["", f"## Generators (AutoBlog, last {ab.get('window_hours')} h): {ab.get('ok', 0)} ok runs"]
    for f in ab.get("failures", []):
        lines.append(f"- {f['workflow']}: {f['kind']} — {'; '.join(f['notes'])}")
    lines += ["", f"## Open alerts: {len(alerts)}"] + [f"- {k}" for k in alerts]
    return "\n".join(lines)


def main():
    alerts = build()
    md = summary(alerts)
    open(os.path.join(ROOT, "out", "summary.md"), "w").write(md)
    print(md)
    if DRY:
        print("\n(dry-run: no issues touched)")
        return
    try:
        gh("POST", "/labels", {"name": LABEL, "color": "d73a4a"})
    except Exception:
        pass
    open_issues = gh("GET", f"/issues?state=open&labels={LABEL}&per_page=100")
    by_title = {i["title"]: i for i in open_issues}
    for title, body in alerts.items():
        if title in by_title:
            old = by_title[title]
            if (old.get("body") or "").strip() != body.strip():
                gh("PATCH", f"/issues/{old['number']}", {"body": body})
                gh("POST", f"/issues/{old['number']}/comments", {"body": "Still happening / changed:\n\n" + body})
        else:
            gh("POST", "/issues", {"title": title, "body": body + "\n\n_Opened by site-autopilot. See RUNBOOK.md._", "labels": [LABEL]})
    for title, i in by_title.items():
        if title not in alerts:
            gh("POST", f"/issues/{i['number']}/comments", {"body": "Resolved on the latest run — closing."})
            gh("PATCH", f"/issues/{i['number']}", {"state": "closed"})


if __name__ == "__main__":
    main()
