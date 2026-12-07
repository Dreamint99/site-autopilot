"""Shared helpers: HTTP fetch, sitemap crawl, config/state IO. Stdlib only."""
import gzip, json, os, re, time, urllib.request, urllib.error
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "Mozilla/5.0 (compatible; SiteAutopilot/1.0; +https://github.com/Dreamint99/site-autopilot)"


def load_config():
    with open(os.path.join(ROOT, "sites.json"), encoding="utf-8") as f:
        return json.load(f)


def state_path(name):
    return os.path.join(ROOT, "state", name)


def load_state(name, default):
    try:
        with open(state_path(name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_state(name, data):
    os.makedirs(os.path.join(ROOT, "state"), exist_ok=True)
    with open(state_path(name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False, sort_keys=True)


def fetch(url, timeout=30, method="GET", data=None, headers=None, retries=2):
    """Returns (status, body_text, final_url). Never raises for HTTP errors."""
    h = {"User-Agent": UA, "Accept-Encoding": "gzip"}
    h.update(headers or {})
    last = None
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=h, method=method)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
                return r.status, raw.decode("utf-8", "replace"), r.geturl()
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", "replace")[:2000]
            except Exception:
                pass
            if e.code in (429, 502, 503, 504) and i < retries:
                time.sleep(5 * (i + 1)); continue
            return e.code, body, url
        except Exception as e:  # timeout / DNS / TLS
            last = str(e)
            if i < retries:
                time.sleep(5 * (i + 1)); continue
    return 0, last or "error", url


def _strip_ns(tag):
    return tag.split("}", 1)[-1]


def crawl_sitemap(url, max_files=400, max_urls=200000):
    """Recursively reads a sitemap or sitemap index. Returns ({loc: lastmod}, errors)."""
    seen_files, urls, errors, queue = set(), {}, [], [url]
    while queue and len(seen_files) < max_files and len(urls) < max_urls:
        sm = queue.pop(0)
        if sm in seen_files:
            continue
        seen_files.add(sm)
        st, body, _ = fetch(sm, timeout=45)
        if st != 200:
            errors.append(f"{sm} -> HTTP {st}")
            continue
        try:
            root = ET.fromstring(body.encode("utf-8"))
        except ET.ParseError as e:
            errors.append(f"{sm} -> XML parse error {e}")
            continue
        kind = _strip_ns(root.tag)
        for node in root:
            loc = lastmod = None
            for c in node:
                t = _strip_ns(c.tag)
                if t == "loc": loc = (c.text or "").strip()
                elif t == "lastmod": lastmod = (c.text or "").strip()
            if not loc:
                continue
            if kind == "sitemapindex":
                queue.append(loc)
            else:
                urls[loc] = lastmod or ""
    return urls, errors


def sitemaps_from_robots(domain):
    st, body, _ = fetch(f"https://{domain}/robots.txt")
    maps = []
    if st == 200:
        for line in body.splitlines():
            if line.lower().startswith("sitemap:"):
                maps.append(line.split(":", 1)[1].strip())
    return st, body, maps


def page_facts(html):
    """Very small HTML inspector: title, meta description, robots, canonical, word count."""
    def meta(name):
        m = re.search(r'<meta[^>]+(?:name|property)=["\']%s["\'][^>]*>' % re.escape(name), html, re.I)
        if not m:
            return ""
        c = re.search(r'content=["\']([^"\']*)["\']', m.group(0), re.I)
        return c.group(1).strip() if c else ""
    t = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    canon = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*>', html, re.I)
    href = re.search(r'href=["\']([^"\']+)["\']', canon.group(0)) if canon else None
    body = re.sub(r"(?is)<(script|style|noscript|svg|header|footer|nav)[^>]*>.*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", body)
    words = len(re.findall(r"\w+", text, re.U))
    return {
        "title": re.sub(r"\s+", " ", t.group(1)).strip() if t else "",
        "description": meta("description"),
        "robots": meta("robots").lower(),
        "canonical": href.group(1) if href else "",
        "words": words,
    }
