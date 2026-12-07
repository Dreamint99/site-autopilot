"""Health monitor for every active site: homepage, robots.txt, sitemap, noindex, GA tag.
Writes out/monitor.json; alerts are raised by alerts.py."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import load_config, fetch, sitemaps_from_robots, page_facts, ROOT

def check(site):
    d = site["domain"]; problems = []
    st, html, final = fetch(f"https://{d}/", timeout=40)
    challenge = bool(re.search(
        r"cf-browser-verification|cdn-cgi/challenge|just a moment|attention required|challenge-platform",
        html, re.I))
    if st != 200:
        problems.append(f"homepage HTTP {st}")
    elif challenge:
        # GitHub-hosted runners are often served a CF interstitial; that is not a site outage.
        print(f"{d:28} homepage is a Cloudflare challenge ({len(html)} bytes) — skipping analytics check")
    else:
        f = page_facts(html)
        if "noindex" in f["robots"]:
            problems.append("homepage has meta robots noindex")
        if not f["title"]:
            problems.append("homepage has no <title>")
        has_analytics = bool(re.search(
            r"googletagmanager\.com|google-analytics\.com|gtag/js|gtag\(|G-[A-Z0-9]{6,}|GTM-[A-Z0-9]+"
            r"|zaraz|clarity\.ms|data-cf-beacon|cloudflareinsights|GoogleAnalyticsObject",
            html, re.I))
        if not has_analytics:
            problems.append(f"no analytics tag found on homepage ({len(html)} bytes)")
    rst, robots, maps = sitemaps_from_robots(d)
    if rst != 200:
        problems.append(f"robots.txt HTTP {rst}")
    elif re.search(r"(?im)^\s*disallow:\s*/\s*$", robots) and re.search(r"(?im)^user-agent:\s*\*", robots):
        # only a problem when the bare "Disallow: /" sits under User-agent: *
        block = re.split(r"(?im)^user-agent:", robots)
        for b in block:
            if b.strip().startswith("*") and re.search(r"(?im)^\s*disallow:\s*/\s*$", b):
                problems.append("robots.txt blocks everything for User-agent: *")
    if not maps:
        maps = [f"https://{d}/sitemap.xml"]
    sm_status = {}
    for m in maps[:3]:
        s, body, _ = fetch(m, timeout=45)
        sm_status[m] = s
        if s != 200 or "<loc>" not in body:
            problems.append(f"sitemap {m} HTTP {s}{'' if s != 200 else ' (no <loc>)'}")
    return {"domain": d, "homepage": st, "robots": rst, "sitemaps": sm_status, "problems": problems}

def main():
    cfg = load_config()
    res = [check(s) for s in cfg["sites"]]
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "out", "monitor.json"), "w"), indent=1)
    for r in res:
        print(f"{r['domain']:28} home={r['homepage']} robots={r['robots']} problems={len(r['problems'])} {'; '.join(r['problems'])}")

if __name__ == "__main__":
    main()
