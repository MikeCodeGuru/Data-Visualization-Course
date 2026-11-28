"""Merge directory + Ad Library results into the final CSV and summary."""
import csv, json, re
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
DATA = HERE / "data"
FIELDS = ["name", "town", "category", "facebook_page_url", "facebook_page_id", "active_ad_count",
          "earliest_ad_start_date", "ad_library_url", "website", "yp_categories", "facebook_source", "match_method", "page_scope", "earliest_date_complete"]


ALIASES = {
    "st johns": "St. John's", "st. johns": "St. John's", "st john's": "St. John's", "st. john's": "St. John's",
    "goose bay": "Happy Valley-Goose Bay", "happy valley-goose bay": "Happy Valley-Goose Bay",
    "grand falls": "Grand Falls-Windsor", "grand falls - windsor": "Grand Falls-Windsor",
    "grand falls-windsor": "Grand Falls-Windsor", "grander": "Gander", "gander": "Gander",
    "conception bay s": "Conception Bay South", "conception bay south": "Conception Bay South",
    "conception bay southouth": "Conception Bay South", "bonavista": "Bonavista",
}


def norm_town(t):
    t = re.sub(r"\s+", " ", t.strip()).rstrip(",")
    return ALIASES.get(t.lower(), t)


def main():
    biz = list(csv.DictReader((DATA / "businesses_with_facebook.csv").open()))
    ads = {}
    for line in (DATA / "ad_library_results.jsonl").open():
        r = json.loads(line)
        ads[r["facebook_url"]] = r
    url_to_pid = {u: a.get("page_id") or u for u, a in ads.items()}
    towns_per_page = {}
    for b in biz:
        if b["facebook_url"]:
            towns_per_page.setdefault(url_to_pid.get(b["facebook_url"], b["facebook_url"]), set()).add(norm_town(b["town"]))
    out, seen = [], set()
    for b in biz:
        a = ads.get(b["facebook_url"])
        if not a or not a.get("active_ads"):
            continue
        town = norm_town(b["town"])
        key = (a["page_id"], town)
        if key in seen:
            continue
        seen.add(key)
        out.append({
            "name": b["name"], "town": town, "category": b["query_category"].title(),
            "facebook_page_url": b["facebook_url"], "facebook_page_id": a["page_id"],
            "active_ad_count": a["active_ads"], "earliest_ad_start_date": a.get("earliest_start_date", ""),
            "ad_library_url": a["ad_library_url"], "website": b["website"], "yp_categories": b["category"],
            "facebook_source": b["facebook_source"], "match_method": a["match_method"],
            "earliest_date_complete": a.get("ads_loaded", 0) >= (a["active_ads"] or 0),
            "page_scope": "multi_location" if len(towns_per_page[url_to_pid.get(b["facebook_url"], b["facebook_url"])]) >= 3 else "local",
        })
    out.sort(key=lambda r: (r["town"], r["category"], r["name"]))
    with (ROOT / "nl_businesses_meta_ads.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(out)

    towns, cats = Counter(r["town"] for r in out), Counter(r["category"] for r in out)
    checked = [a for a in ads.values() if "error" not in a]
    lines = [
        "# NL businesses running Meta ads — summary", "",
        f"Generated {date.today().isoformat()} from public YellowPages.ca listings, business websites and the public Meta Ad Library (country = CA, active ads only).", "",
        "| Stage | Count |", "|---|---|",
        f"| Directory listings collected (NL) | {len(biz)} |",
        f"| Listings with a discoverable Facebook page | {sum(bool(b['facebook_url']) for b in biz)} |",
        f"| Unique Facebook pages checked in Ad Library | {len(checked)} |",
        f"| Unique pages with ≥1 active ad | {len({a['page_id'] for a in checked if a.get('active_ads')})} |",
        f"| Rows in `nl_businesses_meta_ads.csv` (page × town) | {len(out)} |",
        f"| …of which local pages (`page_scope = local`) | {sum(r['page_scope'] == 'local' for r in out)} |", "",
        "## By town", "", "| Town | Businesses with active ads |", "|---|---|",
        *[f"| {t} | {n} |" for t, n in towns.most_common()], "",
        "## By category", "", "| Category | Businesses with active ads |", "|---|---|",
        *[f"| {c} | {n} |" for c, n in cats.most_common()], "",
        "## Method and caveats", "",
        "- Businesses come from YellowPages.ca searches (18 categories × 15 communities); this is a sample, not a census of NL businesses.",
        "- Facebook pages come from the YellowPages listing or the business homepage's social links. Businesses with no discoverable page were not checked.",
        "- Pages linked by numeric ID were checked directly (`view_all_page_id`). Pages linked by vanity URL were resolved by searching the Ad Library for the business name and matching the advertiser's profile URL; a page whose active ads never mention its name can be missed (false negative).",
        "- `active_ad_count` is the Ad Library result count for the page (active, Canada). `earliest_ad_start_date` is the earliest start date among the page's active ads.",
        "- Chains (e.g. one Facebook page for many locations) appear once per town where a listing was found. `page_scope = multi_location` marks pages linked from listings in 3+ towns (usually regional or national brands); filter to `local` for NL-only businesses.",
        "- `match_method`: `page_id` (numeric page link), `vanity_in_keyword_search` (advertiser profile URL matched the linked page), `exact_name_in_keyword_search` (advertiser name equals the business name; the linked vanity URL differed — lower confidence).",
        "- Ad Library data changes daily; re-run `nl_meta_ads/03_check_ad_library.py` to refresh.",
    ]
    (ROOT / "nl_businesses_meta_ads_summary.md").write_text("\n".join(lines) + "\n")
    print(len(out), "rows;", towns.most_common(5), cats.most_common(5))


if __name__ == "__main__":
    main()
