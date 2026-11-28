# NL businesses running Meta ads — data pipeline

Public-data pipeline that produced `nl_businesses_meta_ads.csv` (at the repo root)
and `nl_meta_ads_dashboard.html`:

1. `01_collect_yellowpages.py` — collect NL business listings (name, town, category,
   website, Facebook link) from public YellowPages.ca searches (18 categories x 15 communities, rate-limited).
2. `02_find_facebook_pages.py` — fetch each business homepage and extract its Facebook page link.
3. `03_check_ad_library.py` — in a real browser (Playwright over the local Chrome CDP port), check each
   Facebook page in the public Meta Ad Library (active ads, Canada). Vanity URLs are resolved by
   keyword-searching the library and matching the advertiser profile/name. Resumable via
   `data/ad_library_results.jsonl`; 5-9 s randomized delays.
4. `04_build_outputs.py` — merge into `nl_businesses_meta_ads.csv` and `nl_businesses_meta_ads_summary.md`.

Run order: `python3 01_collect_yellowpages.py && python3 02_find_facebook_pages.py &&
python3 03_check_ad_library.py && python3 04_build_outputs.py`

Open the dashboard: serve the repo root (`python3 -m http.server`) and visit
`nl_meta_ads_dashboard.html`.
