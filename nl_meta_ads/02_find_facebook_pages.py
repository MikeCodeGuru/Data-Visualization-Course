"""Find Facebook page links on each business website (homepage social links)."""
import csv, random, re, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

DATA = Path(__file__).parent / "data"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
FB_RE = re.compile(r"https?://(?:www\.|m\.|web\.|business\.)?facebook\.com/[^\s\"'<>\\)]+", re.I)
SKIP = ("sharer", "share.php", "/plugins/", "/dialog/", "/tr?", "/tr/", "facebook.com/2008", "/events/",
        "/groups/", "/watch", "/hashtag/", "/photo", "/video", "/posts/", "/story.php", "yellowpagesca",
        "/login", "/policy", "/privacy", "l.php", "/help", "/business/", "/legal")


def clean(url):
    url = url.replace("&amp;", "&").rstrip("/.,;")
    if any(s in url.lower() for s in SKIP):
        return ""
    m = re.match(r"https?://[^/]+/(profile\.php\?id=\d+|[^?#]+)", url)
    if not m or m.group(1).lower() in ("", "home.php", "pages", "people"):
        return ""
    tail = m.group(1).rstrip("/")
    return "https://www.facebook.com/" + tail + ("" if "?" in tail else "/")


def lookup(site):
    time.sleep(random.uniform(0.5, 1.5))
    try:
        r = requests.get(site, headers={"User-Agent": UA}, timeout=15)
        for u in FB_RE.findall(r.text):
            c = clean(u)
            if c:
                return c
    except requests.RequestException:
        pass
    return ""


def main():
    rows = list(csv.DictReader((DATA / "businesses_raw.csv").open()))
    for r in rows:
        r["facebook_url"] = clean(r["facebook_url"]) if r["facebook_url"] else ""
        r["facebook_source"] = "yellowpages" if r["facebook_url"] else ""
    sites = sorted({r["website"] for r in rows if r["website"] and not r["facebook_url"]})
    print("websites to check:", len(sites), flush=True)
    with ThreadPoolExecutor(6) as ex:
        found = dict(zip(sites, ex.map(lookup, sites)))
    for r in rows:
        if not r["facebook_url"] and found.get(r["website"]):
            r["facebook_url"], r["facebook_source"] = found[r["website"]], "website"
    with (DATA / "businesses_with_facebook.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("with facebook:", sum(bool(r["facebook_url"]) for r in rows), "of", len(rows))


if __name__ == "__main__":
    main()
