# NL businesses running Meta ads — summary

Generated 2026-11-28 from public YellowPages.ca listings, business websites and the public Meta Ad Library (country = CA, active ads only).

| Stage | Count |
|---|---|
| Directory listings collected (NL) | 2809 |
| Listings with a discoverable Facebook page | 942 |
| Unique Facebook pages checked in Ad Library | 595 |
| Unique pages with ≥1 active ad | 74 |
| Rows in `nl_businesses_meta_ads.csv` (page × town) | 167 |
| …of which local pages (`page_scope = local`) | 73 |

## By town

| Town | Businesses with active ads |
|---|---|
| St. John's | 41 |
| Corner Brook | 23 |
| Gander | 14 |
| Mount Pearl | 13 |
| Grand Falls-Windsor | 10 |
| Stephenville | 10 |
| Labrador City | 7 |
| Bay Roberts | 6 |
| Carbonear | 5 |
| Clarenville | 5 |
| Happy Valley-Goose Bay | 5 |
| Conception Bay South | 4 |
| Lewisporte | 3 |
| Springdale | 3 |
| Deer Lake | 2 |
| Bonavista | 1 |
| Catalina | 1 |
| Channel-Port-aux-Basques | 1 |
| Freshwater Placentia Bay | 1 |
| George's Brook | 1 |
| Kelligrews | 1 |
| Milltown | 1 |
| Paradise | 1 |
| Pasadena | 1 |
| Placentia | 1 |
| Roberts Arm | 1 |
| St Anthony | 1 |
| St. Anthony | 1 |
| St.John’s | 1 |
| Steady Brook | 1 |
| Stephenville Crossing | 1 |

## By category

| Category | Businesses with active ads |
|---|---|
| Restaurants | 32 |
| Clothing Stores | 31 |
| Insurance | 27 |
| Car Dealers | 26 |
| Furniture | 22 |
| Auto Repair | 6 |
| Fitness | 5 |
| Hair Salons | 3 |
| Real Estate | 3 |
| Spas | 3 |
| Dentists | 2 |
| Hotels | 2 |
| Florists | 1 |
| Home Builders | 1 |
| Lawyers | 1 |
| Pet Stores | 1 |
| Physiotherapy | 1 |

## Method and caveats

- Businesses come from YellowPages.ca searches (18 categories × 15 communities); this is a sample, not a census of NL businesses.
- Facebook pages come from the YellowPages listing or the business homepage's social links. Businesses with no discoverable page were not checked.
- Pages linked by numeric ID were checked directly (`view_all_page_id`). Pages linked by vanity URL were resolved by searching the Ad Library for the business name and matching the advertiser's profile URL; a page whose active ads never mention its name can be missed (false negative).
- `active_ad_count` is the Ad Library result count for the page (active, Canada). `earliest_ad_start_date` is the earliest start date among the page's active ads.
- Chains (e.g. one Facebook page for many locations) appear once per town where a listing was found. `page_scope = multi_location` marks pages linked from listings in 3+ towns (usually regional or national brands); filter to `local` for NL-only businesses.
- `match_method`: `page_id` (numeric page link), `vanity_in_keyword_search` (advertiser profile URL matched the linked page), `exact_name_in_keyword_search` (advertiser name equals the business name; the linked vanity URL differed — lower confidence).
- Ad Library data changes daily; re-run `nl_meta_ads/03_check_ad_library.py` to refresh.
