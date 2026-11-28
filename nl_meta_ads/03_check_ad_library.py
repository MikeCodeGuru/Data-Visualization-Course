"""Check each Facebook page in the public Meta Ad Library (active ads, Canada) via the local Chrome (CDP)."""
import asyncio, csv, json, random, re, sys, unicodedata, urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from playwright.async_api import async_playwright

DATA = Path(__file__).parent / "data"
OUT = DATA / "ad_library_results.jsonl"
CDP = "http://localhost:29229"
LIB = "https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=CA&media_type=all"


def page_key(fb_url):
    path = urllib.parse.urlparse(fb_url).path.strip("/")
    q = urllib.parse.parse_qs(urllib.parse.urlparse(fb_url).query)
    if "id" in q:
        return "id", q["id"][0]
    m = re.search(r"(?:^|/|-)(\d{8,})$", path)
    if m:
        return "id", m.group(1)
    return "vanity", path.split("/")[0].lower()


def norm_name(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(ltd|limited|inc|incorporated|co|corp|the)\b\.?", " ", s.replace("&", " and "))
    return re.sub(r"[^a-z0-9]+", "", s)


def iter_nodes(obj, key):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                yield v
            yield from iter_nodes(v, key)
    elif isinstance(obj, list):
        for v in obj:
            yield from iter_nodes(v, key)


def parse_payloads(texts):
    count, ads, captcha = None, {}, False
    for t in texts:
        for chunk in t.split("\n"):
            chunk = chunk.strip()
            if not chunk.startswith("{") or "collated_results" not in chunk and "search_results_connection" not in chunk and "captcha" not in chunk:
                continue
            try:
                obj = json.loads(chunk)
            except json.JSONDecodeError:
                continue
            if any(v is True for v in iter_nodes(obj, "xfb_ad_library_is_captcha_required")):
                captcha = True
            for conn in iter_nodes(obj, "search_results_connection"):
                if isinstance(conn, dict) and isinstance(conn.get("count"), int) and count is None:
                    count = conn["count"]
            for cr in iter_nodes(obj, "collated_results"):
                for ad in cr or []:
                    snap = ad.get("snapshot") or {}
                    ads[ad.get("ad_archive_id")] = {
                        "page_id": ad.get("page_id"), "page_name": snap.get("page_name") or ad.get("page_name"),
                        "page_profile_uri": snap.get("page_profile_uri", ""), "start_date": ad.get("start_date"),
                        "is_active": ad.get("is_active"),
                    }
    return count, ads, captcha


async def load(pg, url, scroll=0):
    texts = []
    async def on_resp(r):
        if "/api/graphql" in r.url:
            try:
                texts.append(await r.text())
            except Exception:
                pass
    pg.on("response", on_resp)
    try:
        await pg.goto(url, wait_until="domcontentloaded", timeout=60000)
        await pg.wait_for_timeout(6000)
        for _ in range(scroll):
            await pg.mouse.wheel(0, 20000)
            await pg.wait_for_timeout(2500)
        for s in await pg.locator("script[type='application/json']").all_text_contents():
            texts.append(s)
    finally:
        pg.remove_listener("response", on_resp)
    return parse_payloads(texts)


async def check(pg, name, fb_url):
    kind, key = page_key(fb_url)
    rec = {"facebook_url": fb_url, "page_id": key if kind == "id" else "", "match_method": "page_id" if kind == "id" else ""}
    if kind == "vanity":
        q = urllib.parse.quote(name)
        _, ads, captcha = await load(pg, f"{LIB}&q={q}&search_type=keyword_unordered")
        if captcha:
            return {**rec, "error": "captcha"}
        for ad in ads.values():
            uri = (ad["page_profile_uri"] or "").rstrip("/").split("/")[-1].lower()
            if uri == key:
                rec.update(page_id=ad["page_id"], match_method="vanity_in_keyword_search")
                break
        if not rec["page_id"]:
            for ad in ads.values():
                if norm_name(ad["page_name"]) == norm_name(name):
                    rec.update(page_id=ad["page_id"], match_method="exact_name_in_keyword_search")
                    break
        if not rec["page_id"]:
            return {**rec, "active_ads": 0, "match_method": "vanity_not_found_in_active_ads"}
        await asyncio.sleep(random.uniform(4, 7))
    url = f"{LIB}&search_type=page&view_all_page_id={rec['page_id']}"
    count, ads, captcha = await load(pg, url)
    if captcha:
        return {**rec, "error": "captcha"}
    if count and len(ads) < count:
        _, ads2, _ = await load(pg, url, scroll=min(6, count // 10 + 1))
        ads.update(ads2)
    ads = {k: v for k, v in ads.items() if v["page_id"] == rec["page_id"]}
    starts = [a["start_date"] for a in ads.values() if a["start_date"]]
    return {**rec, "active_ads": count or 0, "ads_loaded": len(ads),
            "earliest_date_complete": len(ads) >= (count or 0),
            "page_name": next((a["page_name"] for a in ads.values()), ""),
            "earliest_start_date": datetime.fromtimestamp(min(starts), timezone.utc).date().isoformat() if starts else "",
            "ad_library_url": url}


async def main():
    rows = list(csv.DictReader((DATA / "businesses_with_facebook.csv").open()))
    done = set() if "--refresh" in sys.argv else ({json.loads(l)["facebook_url"] for l in OUT.open()} if OUT.exists() else set())
    todo, seen = [], set(done)
    for r in rows:
        if r["facebook_url"] and r["facebook_url"] not in seen:
            seen.add(r["facebook_url"]); todo.append(r)
    print(f"to check: {len(todo)} (already done {len(done)})", flush=True)
    async with async_playwright() as p:
        b = await p.chromium.connect_over_cdp(CDP)
        pg = await b.contexts[0].new_page()
        captchas = 0
        with OUT.open("a") as f:
            for i, r in enumerate(todo):
                try:
                    rec = await check(pg, r["name"], r["facebook_url"])
                except Exception as e:
                    rec = {"facebook_url": r["facebook_url"], "error": repr(e)[:200]}
                rec["name"] = r["name"]
                if rec.get("error") == "captcha":
                    captchas += 1
                    print("captcha detected; backing off", flush=True)
                    if captchas >= 3:
                        sys.exit("stopping: repeated captcha")
                    await asyncio.sleep(300)
                    continue
                f.write(json.dumps(rec) + "\n"); f.flush()
                print(i, r["name"], "|", rec.get("match_method"), rec.get("active_ads"), rec.get("earliest_start_date", ""), rec.get("error", ""), flush=True)
                await asyncio.sleep(random.uniform(5, 9))
        await pg.close()


if __name__ == "__main__":
    asyncio.run(main())
