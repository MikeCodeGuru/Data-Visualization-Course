"""Collect NL businesses from public YellowPages.ca search results."""
import csv, json, random, re, time, urllib.parse
from pathlib import Path
import requests
from bs4 import BeautifulSoup

OUT = Path(__file__).parent / "data" / "businesses_raw.csv"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

TOWNS = ["St. John's", "Mount Pearl", "Paradise", "Conception Bay South", "Corner Brook", "Gander",
         "Grand Falls-Windsor", "Happy Valley-Goose Bay", "Labrador City", "Stephenville",
         "Clarenville", "Carbonear", "Bay Roberts", "Torbay", "Deer Lake"]
CATEGORIES = ["restaurants", "real estate", "car dealers", "dentists", "fitness", "hair salons",
              "furniture", "home builders", "insurance", "lawyers", "auto repair", "spas",
              "florists", "hotels", "pet stores", "clothing stores", "physiotherapy", "optometrists"]
PAGES_PER_QUERY = {"St. John's": 2}


def parse(html, query_town, query_cat):
    soup = BeautifulSoup(html, "lxml")
    for it in soup.select("div.listing"):
        name = it.select_one(".listing__name--link")
        region = it.select_one("[itemprop=addressRegion]")
        if not name or not region or region.text.strip() != "NL":
            continue
        loc = it.select_one("[itemprop=addressLocality]")
        heading = it.select_one(".listing__headings")
        website = facebook = ""
        for a in it.select("a[href*='redirect=']"):
            target = urllib.parse.unquote(a["href"].split("redirect=", 1)[1])
            if "facebook.com" in target:
                facebook = facebook or target
            elif "instagram.com" not in target and not website:
                website = target
        yield {
            "name": name.text.strip(),
            "town": loc.text.strip() if loc else query_town,
            "category": heading.text.strip() if heading else query_cat,
            "website": website,
            "facebook_url": facebook,
            "yp_url": "https://www.yellowpages.ca" + name["href"].split("?")[0],
            "query_town": query_town,
            "query_category": query_cat,
        }


def main():
    s = requests.Session(); s.headers["User-Agent"] = UA
    seen, rows = set(), []
    for town in TOWNS:
        for cat in CATEGORIES:
            for page in range(1, PAGES_PER_QUERY.get(town, 1) + 1):
                url = f"https://www.yellowpages.ca/search/si/{page}/{urllib.parse.quote_plus(cat)}/{urllib.parse.quote_plus(town + ' NL')}"
                try:
                    r = s.get(url, timeout=30)
                except requests.RequestException as e:
                    print("ERR", url, e); continue
                n = 0
                for row in parse(r.text, town, cat) if r.ok else []:
                    if row["yp_url"] in seen:
                        continue
                    seen.add(row["yp_url"]); rows.append(row); n += 1
                print(f"{r.status_code} {town} / {cat} p{page}: +{n} (total {len(rows)})", flush=True)
                time.sleep(random.uniform(2.0, 4.0))
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print("wrote", len(rows), OUT)


if __name__ == "__main__":
    main()
