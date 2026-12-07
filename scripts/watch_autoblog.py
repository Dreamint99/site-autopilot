"""Watches the content generators in Dreamint99/AutoBlog (public repo) and classifies failures:
a 'dedupe-only' failure means the quality gate rejected near-duplicates (topic pool saturated),
not that the pipeline is broken. Writes out/autoblog.json."""
import datetime as dt, io, json, os, re, sys, urllib.request, zipfile
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, UA

REPO = os.environ.get("WATCH_REPO", "Dreamint99/AutoBlog")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
HOURS = int(os.environ.get("WATCH_HOURS", "26"))
# A scheduled workflow that has not succeeded for this many days is "stale".
CRITICAL = {
    "Probashi daily auto-post": 1, "AutoBlog daily auto-post (D1)": 2, "Colours of Bangladesh auto news": 1,
    "VisaPoint Visa Check guides": 2, "Content update (fill pillars + refresh stale)": 2,
    "Search Console + Bing pull": 2, "Daily Taka rate article (probashiinfo)": 2,
    "BMET daily report (probashiinfo)": 2,
}


def api(path, raw=False):
    h = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if TOKEN:
        h["Authorization"] = f"Bearer {TOKEN}"
    with urllib.request.urlopen(urllib.request.Request(f"https://api.github.com{path}", headers=h), timeout=60) as r:
        data = r.read()
    return data if raw else json.loads(data)


def classify(run_id):
    try:
        z = zipfile.ZipFile(io.BytesIO(api(f"/repos/{REPO}/actions/runs/{run_id}/logs", raw=True)))
        text = "\n".join(z.read(n).decode("utf-8", "replace") for n in z.namelist() if n.endswith(".txt"))
    except Exception as e:
        return "unknown", [f"could not read logs: {str(e)[:80]}"]
    fails = sorted(set(re.findall(r"FAILED: no article published for (\w+)", text)))
    dup = len(re.findall(r"near-duplicate of existing article", text))
    thin = len(re.findall(r"article too thin", text))
    rl = len(re.findall(r"Error code: 429", text))
    tb = len(re.findall(r"Traceback \(most recent call last\)", text))
    notes = [f"sites with 0 posts: {', '.join(fails) or '-'}", f"near-duplicate rejects: {dup}",
             f"thin rejects: {thin}", f"LLM 429s: {rl}", f"tracebacks: {tb}"]
    if fails and tb == 0 and dup >= len(fails):
        return "dedupe-only", notes
    return "error", notes


def main():
    now = dt.datetime.now(dt.timezone.utc)
    runs = api(f"/repos/{REPO}/actions/runs?per_page=100")["workflow_runs"]
    recent = [r for r in runs if (now - dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))).total_seconds() < HOURS * 3600]
    out = {"window_hours": HOURS, "failures": [], "stale": [], "ok": 0}
    for r in recent:
        if r["conclusion"] == "failure":
            kind, notes = classify(r["id"])
            out["failures"].append({"workflow": r["name"], "url": r["html_url"], "at": r["created_at"], "kind": kind, "notes": notes})
        elif r["conclusion"] == "success":
            out["ok"] += 1
    wfs = {w["name"]: w["id"] for w in api(f"/repos/{REPO}/actions/workflows?per_page=100")["workflows"]}
    for name, days in CRITICAL.items():
        t = None
        if name in wfs:
            ok = api(f"/repos/{REPO}/actions/workflows/{wfs[name]}/runs?status=success&per_page=1")["workflow_runs"]
            t = ok[0]["created_at"] if ok else None
        age = (now - dt.datetime.fromisoformat(t.replace("Z", "+00:00"))).days if t else None
        if age is None or age > days:
            out["stale"].append({"workflow": name, "last_success": t, "max_days": days})
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "out", "autoblog.json"), "w"), indent=1)
    print(json.dumps({"ok": out["ok"], "failures": [(f["workflow"], f["kind"]) for f in out["failures"]], "stale": out["stale"]}, indent=1))


if __name__ == "__main__":
    main()
