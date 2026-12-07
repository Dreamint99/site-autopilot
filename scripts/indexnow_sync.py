"""Finds new/updated URLs in each site's sitemap, runs a quality gate on them, and submits only
the URLs that pass to IndexNow (Bing, Yandex, Seznam, Naver...). URLs that fail the gate are NOT
submitted and are listed in out/indexnow.json for the alert step.

Usage: python scripts/indexnow_sync.py [--dry-run]
State: state/sitemap_<domain>.json  {url: lastmod}, state/pending_<domain>.json [urls]
"""
import datetime as dt, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import load_config, load_state, save_state, crawl_sitemap, sitemaps_from_robots, fetch, page_facts, ROOT

DRY = "--dry-run" in sys.argv or os.environ.get("AUTOPILOT_DRY_RUN") == "true"
ENDPOINT = "https://api.indexnow.org/indexnow"


def recent(lastmod, days):
    if not lastmod:
        return False
    try:
        d = dt.datetime.fromisoformat(lastmod.replace("Z", "+00:00")[:25])
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return (dt.datetime.now(dt.timezone.utc) - d).days <= days
    except Exception:
        return False


def gate(url, site, thin_words, seen_titles):
    """Quality gate. Returns (ok, reason, facts)."""
    from urllib.parse import urlparse
    if urlparse(url).path.rstrip("/") in {x.rstrip("/") for x in site.get("noindex_paths", [])}:
        return False, "noindex at the edge (X-Robots-Tag rule), not submitted", {}
    st, html, final = fetch(url, timeout=40, retries=1)
    if st != 200:
        return False, f"HTTP {st}", {}
    f = page_facts(html)
    if "noindex" in f["robots"]:
        return False, "page is noindex (left alone, not submitted)", f
    if not f["title"]:
        return False, "no <title>", f
    if f["canonical"] and f["canonical"].rstrip("/") != url.rstrip("/") and f["canonical"].startswith("http"):
        return False, f"canonical points elsewhere ({f['canonical']})", f
    if f["words"] < thin_words:
        return False, f"thin page ({f['words']} words < {thin_words})", f
    key = f["title"].lower()
    if key in seen_titles and seen_titles[key] != url:
        return False, f"duplicate <title> with {seen_titles[key]}", f
    seen_titles[key] = url
    return True, "ok", f


def submit(domain, key, urls):
    body = json.dumps({"host": domain, "key": key, "keyLocation": f"https://{domain}/{key}.txt",
                       "urlList": urls}).encode()
    st, resp, _ = fetch(ENDPOINT, method="POST", data=body, timeout=60,
                        headers={"Content-Type": "application/json; charset=utf-8"})
    return st, resp[:300]


def main():
    cfg = load_config(); lim = cfg["limits"]; report = []
    for site in cfg["sites"]:
        d = site["domain"]
        if not site.get("indexnow"):
            continue
        excl = site.get("exclude_paths", [])
        _, _, maps = sitemaps_from_robots(d)
        maps = maps or [f"https://{d}/sitemap.xml"]
        urls, errors = {}, []
        for m in maps:
            u, e = crawl_sitemap(m); urls.update(u); errors += e
        urls = {u: lm for u, lm in urls.items()
                if re.match(rf"https?://{re.escape(d)}(/|$)", u) and not any(p in u for p in excl)}
        prev = load_state(f"sitemap_{d}.json", None)
        pending = load_state(f"pending_{d}.json", [])
        if prev is None:  # first run: baseline, only recently-modified URLs become candidates
            cand = [u for u, lm in urls.items() if recent(lm, lim["first_run_recent_days"])]
        else:
            cand = [u for u, lm in urls.items() if u not in prev or (lm and lm != prev.get(u))]
        cand = list(dict.fromkeys(pending + cand))
        cand = [u for u in cand if u in urls]  # drop URLs removed from the sitemap
        cap = lim["indexnow_max_urls_per_site_per_run"]
        audit_cap = lim.get("gate_max_fetch_per_site_per_run", 60)
        to_check, carry = cand[:audit_cap], cand[audit_cap:]
        passed, failed, seen = [], [], {}
        for u in to_check:
            ok, why, _ = gate(u, site, lim["thin_words"], seen)
            (passed if ok else failed).append(u if ok else {"url": u, "reason": why})
        passed = passed[:cap]
        sub = {"status": None}
        if passed and not DRY:
            st, resp = submit(d, site["indexnow_key"], passed)
            sub = {"status": st, "response": resp}
        elif passed:
            sub = {"status": "dry-run"}
        ok_sub = DRY or not passed or sub["status"] in (200, 202)
        # persist: only advance the baseline when the submit worked
        if ok_sub and not DRY:
            save_state(f"sitemap_{d}.json", urls)
            save_state(f"pending_{d}.json", carry)
        report.append({"domain": d, "sitemap_urls": len(urls), "sitemap_errors": errors[:10],
                       "candidates": len(cand), "checked": len(to_check), "passed": len(passed),
                       "failed": failed[:50], "carried_to_next_run": len(carry), "submit": sub,
                       "first_run": prev is None})
        print(f"{d:28} urls={len(urls)} cand={len(cand)} pass={len(passed)} fail={len(failed)} carry={len(carry)} submit={sub['status']}")
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    json.dump(report, open(os.path.join(ROOT, "out", "indexnow.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
