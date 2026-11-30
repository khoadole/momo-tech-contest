# Price and listing data acquisition for the shopping agent (Vietnam, late Nov 2026)

**Test setup (applies to every hands-on result below)**
- **Date and IP:** tests ran on 2026-11-29 between 00:40 and 00:47 +07:00 from a Vietnamese residential IP (Viettel AS7552, HCMC, per `curl https://ipinfo.io/json`). **None of this was tested from AWS.** A datacenter IP may be treated more harshly, so rerun the probe from the deploy region on day 1.
- **Method:** Python `requests` 2.34, a Chrome 131 desktop User-Agent and `Accept-Language: vi-VN`. GET only, no login, no cookies, no captcha solving.
- **Probe script:** a round-robin probe with rounds 21 s apart. Totals across all runs, from `log.jsonl`: 1–7 requests per site. Hasaki and BHX got 7 each, Lazada 6 and TGDĐ 5; the rest 1–4. The maximum in any 60 s window was 3, for Hasaki and BHX, and 2 or fewer for every other site.
- **Where the scripts live:**
  - Copied into the repo under `docs/research_notes/scripts/price_acq/`: `probe2.py` (the probe), `extract.py` (a generic JSON-LD/OG product extractor) and `t1.json`–`t6.json` (the URL lists).
  - The copied `t*.json` files have the robots-disallowed search URLs and the Lazada review endpoint removed, so they are safe to rerun from AWS.
  - Raw downloads are untrusted data in `/tmp/claude-1000/-home-cxview-data-khoa-do-randomshit-momo-tech-contest/81200ff8-3310-407d-9a11-d8de9e64882f/scratchpad/crawl/dl/` (ephemeral), with the log at `dl/r1/log.jsonl` etc.
  - Command: `python3 -I probe2.py t1.json dl/r1`, then `python3 -I extract.py dl/r2/*.bin`.
- **Robots disclosure:** round 1 fetched each site's robots.txt and its search page in the same run. One search-page GET per site was therefore sent *before* the robots rules were evaluated. For five sites the search path turned out to be disallowed (see Q1). Those results are reported for completeness only. **Do not use those endpoints.**
- **Subagent tags:** vendor and affiliate facts in Q3–Q5 came partly from a research subagent. [F] means the page was fetched and read. [S] means search-snippet only: verify it before relying on it.

## Q1. Search by name and by link on VN marketplaces and retailer chains: what works with plain HTTP?

### Takeaway
**By link**, plain HTTP covers almost every source except Shopee, TikTok Shop and Guardian. **By name**, it covers far fewer sources.
- **Search by name:** only five sources returned products in the server response:
  - Tiki `api/v2/products?q=` (JSON)
  - Lazada `catalog/?q=…&ajax=true` (JSON)
  - GearVN (SSR HTML)
  - Nguyễn Kim (`__NEXT_DATA__`)
  - ĐMX, via a redirect to an SSR category page

  The Tiki and Lazada JSON return price, list price, rating, review count, seller and stock in about 0.15–0.6 s. TGDĐ, Hasaki and CellphoneS search pages returned 0 products in server HTML; we did not verify why (likely client-side loading).
- **Relevance is the problem.** For "iphone 15 128gb", Tiki's top 5 results were phone cases, and Lazada's top results were obfuscated-name phones priced at ₫825–896k. So a model/title-matching plus price-sanity step is mandatory before any "cheapest" claim.
- **Search by link:** every retailer tested exposes a server-rendered JSON-LD `Product` with `Offer.price`, `priceCurrency` and `availability` on product pages, often also `AggregateRating`, `OfferShippingDetails` and `WarrantyPromise`. That covers TGDĐ, ĐMX, CellphoneS, FPT Shop, Hoàng Hà, Phong Vũ, GearVN, Nguyễn Kim, BHX and Pharmacity.
- **Robots constraint:** CellphoneS, FPT Shop, Hoàng Hà, Phong Vũ and BHX **disallow their search paths** in robots.txt. To find products on those sites by name, use their category pages (JSON-LD `ItemList`), their sitemaps, or an aggregator (Q2).
- **Name → product URL via category pages:**
  - Worked for TGDĐ (`/dtdd-apple-iphone` contains `/dtdd/iphone-15`), FPT Shop (`/dien-thoai/apple-iphone` contains `/dien-thoai/iphone-15`) and Hoàng Hà (`/dien-thoai-di-dong/iphone` contains the iPhone 15 128GB PDP link).
  - Did not work for CellphoneS: `/mobile/apple.html` contained no iPhone 15 PDP link, only image URLs.
- **Unusable:** Guardian sits behind a Cloudflare challenge. Sendo did not connect at all, which is consistent with reports that its marketplace closed.

### Cited Findings
**Acquisition matrix (all tests 2026-11-29, VN residential IP)**

Status codes are what the site returned to our request. "SSR" means the data is in the server-rendered HTML. Latency is wall time for `requests.get`. Columns: Search status (search by name), PDP status (product page, i.e. search by link).

| Source | Search by name: endpoint | Search status · latency · format | Robots on search | PDP (by link): what's in server HTML | PDP status · latency | Relevance and other notes |
|---|---|---|---|---|---|---|
| **Tiki** | `GET tiki.vn/api/v2/products?q=…&limit=&page=` | 200 · 0.15–0.57 s · JSON | not disallowed | JSON API `api/v2/products/{id}` (prior test) | 200 (prior) | Top 5 for "iphone 15 128gb" were all phone cases (495 hits). `category=1789` returned 3 tablets. |
| **Lazada** | `GET lazada.vn/catalog/?q=…&ajax=true` | 200 · 0.44 s · JSON (152–184 KB, 40 items/page) | allowed | JSON-LD Product (AggregateOffer) and price in visible text. For the iPhone 16 PDP the JSON-LD had **no price**; "24.990.000 ₫" appeared only in the text. | 200 · 0.40 s | Default ranking showed spam ("Xia0mi P0C0" at ₫825k). `service=official` (total 4080→2990) returned phones, but no iPhone 15: the top 5 were Samsung A07, Redmi 15, iPhone 16 (Apple Flagship Store), Galaxy A17 and a ₫930k "BDF M3PRO". Adding `sort=priceasc` returned shoes. Review API hit an **x5sec "punish" captcha**. |
| **Thế Giới Di Động** | `/tim-kiem?key=` | 200 · 0.27 s · HTML shell, **0 products in server HTML** (cause not verified) | allowed, but `Crawl-delay: 5` | JSON-LD Product per color variant: price, InStock, `priceValidUntil`, shipping, warranty | 200 · 0.36 s | Category page `/dtdd-apple-iphone` has a JSON-LD `ItemList` (12 items) and `AggregateOffer` low/high. |
| **Điện Máy Xanh** | `/tim-kiem?key=` | 200 · 1.06 s. It **redirected to a category page** (`/tu-lanh-samsung`) with a JSON-LD ItemList of 32 items and 286 prices in HTML. | allowed | JSON-LD Product: price 12,996,000, InStock, rating 4.9 / 274, warranty, shipping | 200 · 0.15 s | Same platform as TGDĐ. |
| **CellphoneS** | `/catalogsearch/result?q=` | 200 · 0.49 s · 0 prices in server HTML | **Disallowed** (`/catalogsearch/`) | JSON-LD Product: price, seller "CELLPHONES", rating 4.9 / 102, **5 Review objects** | 200 · 0.12 s | Category `/mobile/apple.html` is SSR, with AggregateOffer and 204 prices. |
| **FPT Shop** | `/tim-kiem/…` | **410** · 0.9 s | **Disallowed** (`/tim-kiem/`) | JSON-LD Product: price 20,990,000, rating 4.9 / 787, `priceValidUntil` | 200 · 0.91 s (1.5 MB page) | Category `/dien-thoai/apple-iphone` has 13 Product objects in JSON-LD. |
| **Hoàng Hà Mobile** | `/tim-kiem?q=` | 200 · 0.18 s · "Không tìm thấy sản phẩm phù hợp" (JS) | **Disallowed** (`/tim-kiem`) | JSON-LD Product: price, seller, rating 4.6 / 21, shipping | 200 · 0.22 s | The category page had 0 prices in HTML. |
| **Phong Vũ** | `/search?router=productListing&query=` | 200 · 0.58 s · Next.js | **Disallowed** (`/search?*`) | JSON-LD Product: price, sku, InStock; plus `__NEXT_DATA__` | 200 · 0.76 s | — |
| **GearVN** (Haravan) | `/search?q=` | 200 · 0.83 s · **SSR HTML with prices** (57 price strings) | allowed (Cloudflare content-signal `search=yes, ai-train=no, use=reference`) | JSON-LD Product: price, seller, shipping, return policy, `og:type=product` | 200 · 0.55 s | The `/products/{handle}.js` JSON endpoint returned 404. |
| **Nguyễn Kim** | `/search?query=` (redirect from `/tim-kiem.html`) | 200 · 1.29 s · **`__NEXT_DATA__.productSearchData`** JSON: `price`, `salePrice`, `finalPrice`, `stockStatus`, slugs | allowed | JSON-LD Product: price 20,799,000, InStock, seller, shipping, return policy | 200 · 1.51 s | Top results for "iphone 15" were accessories. |
| **Hasaki** | `/catalogsearch/result?q=` | 200 · 0.25–0.31 s · 0 prices in server HTML | allowed (only `*utm_source` is disallowed for `*`) | Not tested, because no product URL was found. The category page had 0 product links in server HTML. The sitemap index (37 `<loc>` category sitemaps) gave nothing usable: the guessed `chong-nang-da-mat-c11.xml` returned 404, `dien-thoai-c2757.xml` was 101 B (empty), and `product-off-web.xml` was not fetched. | — | — |
| **Guardian** | `/search?q=` | **403 "Just a moment..."** (Cloudflare challenge) · 0.13 s | `/catalog/` disallowed | homepage also 403 | 403 | Blocked. Captcha bypass is out of scope. |
| **Bách Hóa Xanh** | `/tim-kiem?key=` | 200 · 0.11 s · JS shell | **Disallowed** (`/tim-kiem?key=*`) | JSON-LD Product (AggregateOffer) price 150,000, InStock, `priceValidUntil` | 200 · 0.11 s | Sitemap `/sitemapnew/sitemap-product` has 200 sub-sitemaps of product URLs. |
| **Pharmacity** | — | — | `Crawl-delay: 20` for `*` | JSON-LD Product: price 518,500, rating 4.4. Its `reviewCount` of 134,624 looks implausible. | 200 · 0.37 s | Added because it appeared in web search for cosmetics. |
| **Long Châu** | — | — | `/tim-kiem`, `?keyword=` disallowed | No JSON-LD Product (`og:type=article`), but prices are in SSR text (496.000đ) and `__NEXT_DATA__` is present | 200 · 0.57 s | — |
| **Sendo** | — | **ConnectTimeout** (20 s) on 443 and 80, even though DNS resolves to 103.137.187.129 | — | — | — | Consistent with the closure reports below. |

Sources for the matrix (tested URLs):
- [Tiki search API](https://tiki.vn/api/v2/products?q=iphone%2015%20128gb&limit=5&page=1)
- [Lazada catalog ajax](https://www.lazada.vn/catalog/?q=iphone+15+128gb&ajax=true), [Lazada PDP iPhone 16](https://www.lazada.vn/products/pdp-i2792147558.html)
- [TGDĐ search](https://www.thegioididong.com/tim-kiem?key=iphone+15+128gb), [TGDĐ PDP](https://www.thegioididong.com/dtdd/iphone-15)
- [ĐMX search → category](https://www.dienmayxanh.com/tim-kiem?key=tu+lanh+samsung), [ĐMX PDP](https://www.dienmayxanh.com/tu-lanh/samsung-inverter-406-lit-rt42cg6584b1sv)
- [CellphoneS PDP](https://cellphones.com.vn/iphone-15.html), [FPT Shop PDP](https://fptshop.com.vn/dien-thoai/iphone-15), [Hoàng Hà PDP](https://hoanghamobile.com/dien-thoai-di-dong/apple-iphone-15-128gb-chinh-hang-vn-a)
- [Phong Vũ PDP](https://phongvu.vn/chuot-gaming-asus-tuf-m3-gen-ii--s230901164)
- [GearVN search](https://gearvn.com/search?q=chuot+logitech+g102), [GearVN PDP](https://gearvn.com/products/chuot-logitech-g102-lightsync-rgb-black)
- [Nguyễn Kim search](https://www.nguyenkim.com/search?query=iphone+15), [Nguyễn Kim PDP](https://www.nguyenkim.com/dien-thoai-di-dong-iphone-15-black-128gb-a3090-vie-10062497)
- [Hasaki search](https://hasaki.vn/catalogsearch/result?q=kem%20chong%20nang%20la%20roche), [Guardian](https://www.guardian.com.vn/search?q=kem+chong+nang)
- [BHX PDP](https://www.bachhoaxanh.com/nuoc-mam/combo-2-chai-nuoc-mam-nam-ngu-phu-quoc-dam-dac-32-do-dam-500ml)
- [Pharmacity PDP](https://www.pharmacity.vn/kem-chong-nang-khong-mau-la-roche-posay-anthelios-xl-anti-shine-non-perfumed-dry-touch-gel-cream-spf50-50ml.html), [Long Châu PDP](https://nhathuoclongchau.com.vn/duoc-my-pham/kem-chong-nang-tham-nhanh-khong-nhon-rit-la-roche-posay-anthelios-uvair-serum-solaire-spf-50-pa-50-ml.html)

**Field detail from the JSON endpoints**
- **Tiki search items** carry: `id, name, price, original_price, discount, discount_rate, rating_average, review_count, quantity_sold{text,value}, seller_id, seller_name, is_from_official_store, tiki_verified, is_authentic, brand_name, availability, inventory_status, freeship_campaign, badges_v3, url_path` (with `spid`) and `paging.total`. — [Tiki search API](https://tiki.vn/api/v2/products?q=iphone%2015%20128gb&limit=5&page=1)
- **Tiki reviews API**
  - `GET tiki.vn/api/v2/reviews?product_id=278628866&limit=5&page=1&sort=score|desc` returned 200 in 0.18 s.
  - The response has `rating_average` 4.9, `reviews_count` 78, a star histogram, `attribute_vote_summary` and paging (16 pages).
  - Each review has `title, content, rating, created_at, thank_count, images, seller, delivery_rating`, plus `created_by.purchased = true`, which marks a verified buyer.
  - One review complains that the listed price was 37.99M but the item sold at 39.99M, which is a useful price-honesty signal.
  - Robots disallows only `/api/v2/reviews/writable`.
  - Source: [Tiki reviews API](https://tiki.vn/api/v2/reviews?product_id=278628866&limit=5&page=1&sort=score%7Cdesc)
- **Lazada search items** carry: `itemId, skuId, name, price, priceShow, originalPrice, discount, ratingScore, review, sellerId, sellerName, brandName, inStock, location, itemUrl, isSponsored, icons` (badge codes, not decoded) and `mainInfo.totalResults`. — [Lazada catalog ajax](https://www.lazada.vn/catalog/?q=iphone+15+128gb&ajax=true&service=official)
- **Lazada reviews**: `my.lazada.vn/pdp/review/getReviewList?itemId=…` returned a 1.6 KB page that redirects to `…/_____tmd_____/punish?x5secdata=…`, which is a slider-captcha wall. **Do not use it.** — [tested endpoint](https://my.lazada.vn/pdp/review/getReviewList?itemId=2792147558&pageSize=5&filter=0&sort=0&pageNo=1)

**Price cross-check, iPhone 15 128GB, same hour, direct PDPs (JSON-LD)**

| Retailer | Price |
|---|---|
| TGDĐ (3 color variants; a 4th Product object had no name or price) | 20,990,000 |
| CellphoneS | 20,990,000 |
| FPT Shop | 20,990,000 |
| Hoàng Hà | 20,990,000 |
| Nguyễn Kim | 20,799,000 (its `__NEXT_DATA__` shows a list price of 22,469,000) |

Sources: [TGDĐ](https://www.thegioididong.com/dtdd/iphone-15), [CellphoneS](https://cellphones.com.vn/iphone-15.html), [FPT Shop](https://fptshop.com.vn/dien-thoai/iphone-15), [Hoàng Hà](https://hoanghamobile.com/dien-thoai-di-dong/apple-iphone-15-128gb-chinh-hang-vn-a), [Nguyễn Kim](https://www.nguyenkim.com/dien-thoai-di-dong-iphone-15-black-128gb-a3090-vie-10062497)

**Robots.txt facts**
- **Disallowed search paths:**
  - CellphoneS `Disallow: /catalogsearch/` and `/lapi/*` — [robots](https://cellphones.com.vn/robots.txt)
  - FPT Shop `Disallow: /tim-kiem/` — [robots](https://fptshop.com.vn/robots.txt)
  - Hoàng Hà `Disallow: /tim-kiem` — [robots](https://hoanghamobile.com/robots.txt)
  - Phong Vũ `Disallow: /search?*` — [robots](https://phongvu.vn/robots.txt)
  - BHX `Disallow: /tim-kiem?key=*` — [robots](https://www.bachhoaxanh.com/robots.txt)
- **Crawl-delay:** TGDĐ `Crawl-delay: 5`, disallows `/price/` and `/commentv3`–`v4` — [robots](https://www.thegioididong.com/robots.txt). ĐMX disallows `/aj/` and `/price/` — [robots](https://www.dienmayxanh.com/robots.txt).
- **Allow-all for `*`:**
  - Nguyễn Kim (`Allow: /`) — [robots](https://www.nguyenkim.com/robots.txt)
  - Lazada (only login and `/undefined/` are disallowed) — [robots](https://www.lazada.vn/robots.txt)
  - Hasaki (only `*utm_source`) — [robots](https://hasaki.vn/robots.txt)
- **GearVN** (Cloudflare-managed) allows `*` but signals `ai-train=no, use=reference` and disallows ClaudeBot, GPTBot, CCBot and others. — [robots](https://gearvn.com/robots.txt)
- **Sendo:** the marketplace stopped in 2025 to focus on Sendo Farm, and Sendo Farm itself shut down on 10/07/2026. — [Tuổi Trẻ](https://tuoitre.vn/sendo-farm.html), [VIR](https://vir.com.vn/sendo-farm-to-shut-down-as-part-of-restructuring-155978.html), [VnEconomy](https://vneconomy.vn/lan-thu-hai-sen-do-rut-chan-khoi-thuong-mai-dien-tu.htm). Sources disagree on whether the 2025 announcement was in March or April.

### Inferences
- **Per-source extraction:** one generic JSON-LD `Product`/`Offer` extractor (`extract.py`, about 60 lines) covers the by-link path for about 10 retailer chains. No per-site parser is needed, except a price-from-text fallback for Lazada, where AggregateOffer can lack a price, and for Long Châu. Tiki and Lazada search need two small JSON adapters.
- **Name search plan:**
  1. Query Tiki and Lazada JSON in parallel.
  2. Query GearVN, Nguyễn Kim, Hasaki (if a JSON route is found) and TGDĐ/ĐMX search, which is allowed but JS-rendered on TGDĐ; ĐMX sometimes redirects to SSR category pages.
  3. Query the websosanh aggregator (Q2) to discover offers at CellphoneS, FPT, Hoàng Hà, BHX and Shopee.
  4. Re-fetch the retailer PDP by link to confirm the price.
- **Mandatory filter:** marketplace search results must pass a matching step before they are compared. Steps: normalized model tokens (e.g. "iphone 15" + "128gb", excluding "ốp", "cường lực", "pro" when not asked), the same category, and a price sanity band (e.g. drop offers below 40% of the retailer median). Without it the agent would "recommend" an ₫825k fake phone.
- **Retailer reviews:** CellphoneS and FPT embed some `Review` objects in JSON-LD, and Tiki's reviews API is clean. TGDĐ's comment paths are robots-disallowed.

### Gaps
- No test from an AWS IP. This is the biggest risk for an 8-day freeze.
- Hasaki PDP not tested. TGDĐ, Hasaki and CellphoneS search result XHR endpoints were not discovered (they are JS-loaded).
- Lazada `icons` badge codes (e.g. 167007, 152457) were not mapped to LazMall/Official. `service=official` did not return only Flagship/Mall sellers.
- No ToS documents were read for any site. robots.txt is not a licence.
- Watsons VN, MediaMart, Điện Máy Chợ Lớn and Chiaki were not tested.

## Q2. Can price-comparison aggregators or Google Shopping replace crawling?

### Takeaway
No. They are useful for discovery only.
- **websosanh.vn** is SSR, allowed by robots for `/s/<query+with+plus>`, and returns about 36 offer cards per query in about 0.9 s, including Shopee, Lazada and Tiki offers. But its retailer prices were **stale or wrong** against same-hour direct PDP checks: CellphoneS, FPT and TGDĐ were off by +0.5 to +1.0M, and Hoàng Hà by −1.0M. Its outbound links (`direct.htm`) are robots-disallowed, so no deep link to the Shopee item can be obtained.
- **Google Shopping:** scraping it directly is disallowed by robots. The SerpApi route is untested for VN.
- **Metric.vn** is an analytics SaaS with no public API found.
- **Beecost** now redirects to muathongminh.vn, a JS-only (Nuxt) shell.

### Cited Findings
- **websosanh search**: `GET websosanh.vn/s/iphone+15+128gb` returned 200 in 0.92 s (146 KB).
  - The JSON-LD `Product` + `AggregateOffer` says `offerCount` 1108 and lowPrice 15,290,000.
  - We parsed 36 SSR cards (name, price, discount, merchant). Merchants: cellphones 5, galaxydidong 5, shopee 4, mediamart 4, fptshop 3, tiki 3, hoangha 2, lazada 2, tgdd 1, ĐMX 1, others.
  - The first cards are ads (`ads-badge`, `adsid=`).
  - Source: [websosanh search](https://websosanh.vn/s/iphone+15+128gb)
- **websosanh vs direct PDPs (same hour, 2026-11-29)**

  | Retailer | websosanh card | Direct PDP |
  |---|---|---|
  | CellphoneS ("iPhone 15 128GB \| Chính hãng VN/A") | 21,490,000 | 20,990,000 |
  | FPT Shop ("iPhone 15 128GB") | 21,490,000 | 20,990,000 |
  | TGDĐ ("iPhone 15 128GB") | 21,990,000 | 20,990,000 |
  | Hoàng Hà (ad card) | 19,990,000 | 20,990,000 |

  - The Shopee cards showed 16.99–17.99M, which cannot be verified.
  - Only the Hoàng Hà row rests solely on an ad card. Non-ad cards show the same gaps: two more CellphoneS "Chính hãng VN/A" cards at 21,490,000, three FPT cards at 21,490,000, and TGDĐ at 21,990,000.
  - websosanh also mixes in used units (CellphoneS "Cũ Đẹp" 14,990,000), so filter on condition too. Sources: [websosanh](https://websosanh.vn/s/iphone+15+128gb), [CellphoneS](https://cellphones.com.vn/iphone-15.html), [FPT](https://fptshop.com.vn/dien-thoai/iphone-15), [TGDĐ](https://www.thegioididong.com/dtdd/iphone-15)
- **websosanh robots** allows `/` but disallows `/api/*`, `/search-api/*`, `/compare-api/*`, `/*direct.htm`, `*/merchant-redirect.htm`, `/s/*%20*` (use `+`, not `%20`) and `/*p=*`. A compare URL redirected to a category page (`/dien-thoai-iphone/cat-89.htm`, 200). — [robots](https://websosanh.vn/robots.txt), [category](https://websosanh.vn/dien-thoai-iphone/cat-89.htm)
- **Google robots** `User-agent: *` has `Disallow: /search`, with only `/search?*tbm=map` and a few info pages allowed, so the Shopping SERP (`tbm=shop`) is disallowed. We did not fetch it. — [google.com/robots.txt](https://www.google.com/robots.txt)
- **SerpApi Google Shopping API**:
  - Takes `gl`, `hl`, `location` and `google_domain`, and links to a separate supported-countries list.
  - Its sample response has `multiple_sources` and an immersive-product token for per-seller offers.
  - The page does not state the credit cost: "Cached searches are free."
  - Pricing: free 250/month (50/hour), $25 for 1k, $75 for 5k. [S]
  - Sources: [SerpApi Google Shopping](https://serpapi.com/google-shopping-api), [SerpApi pricing](https://serpapi.com/pricing)
- **Google Merchant Center** lists Vietnam among Shopping countries and marks it **beta**. [S] — [Google Merchant Center help](https://support.google.com/merchants/answer/160637)
- **DataForSEO Google Shopping**: about $0.001 per SERP page on Standard, $0.002 on Priority. Sources disagree on the billing unit. [S] — [DataForSEO pricing](https://dataforseo.com/pricing/merchant/google-shopping-api)
- **Metric.vn**: the homepage (200, 932 KB, "Nền tảng tổng hợp và khai thác dữ liệu") and `/api` and `/bang-gia` (both redirected to the homepage). We found no public API or price list. It sells marketplace analytics (DEMI). [S] — [metric.vn](https://metric.vn/), [Brands Vietnam](https://www.brandsvietnam.com/congdong/topic/metric-ra-mat-demi-giai-phap-phan-tich-thi-truong-tmdt-danh-cho-nganh-beauty-personal-care)
- **Beecost**: `beecost.vn` redirected to `muathongminh.vn`, which returned 200 with a 5.3 KB Nuxt shell (no SSR data). — [muathongminh.vn](https://muathongminh.vn/)

### Inferences
- Use websosanh as a **discovery and coverage layer**: it shows "which merchants sell model X, and at roughly what price". In particular it is the only free, robots-allowed place where Shopee offers show up by name. Label those prices "tham khảo (websosanh, có thể chưa cập nhật)" (reference only, may be stale) and never present them as the live Shopee price.
- Google Shopping via SerpApi is worth 5 free test queries on day 1 (`engine=google_shopping&gl=vn&hl=vi&q=iphone 15 128gb`). If it returns Shopee/Lazada sellers with prices, it becomes a legitimate paid discovery source at about $25/month. Otherwise drop it.

### Gaps
- SerpApi, SearchAPI.io and DataForSEO were not tested live (no keys). Whether VN Shopping results include Shopee or TikTok sellers is unknown.
- websosanh's freshness was measured for a single product; one sample is not a rate. Its ToS was not read.
- We found no Shopee/Lazada price-history site that is still alive with a public, robots-allowed endpoint.

## Q3. Official and affiliate APIs: which give legitimate Shopee/TikTok/Lazada price data, and can we get access by 02/12?

### Takeaway
- **Shopee:** the only legitimate path is the **Shopee Affiliate Open API** (GraphQL `productOfferV2` with keyword search, returning price, priceMin/Max, sales, rating and shopName). It requires an approved affiliate account plus Open API access. VN sources say 3–5 days just for affiliate approval, so it is realistic by 02/12 **only if a teammate already has an approved affiliate.shopee.vn account**.
- **TikTok Shop:** the most concrete lead is **AccessTrade `v2/tiktokshop_product_feeds`**: keyword search with sales_price, original_price, units_sold and shop name. Signup speed and whether a campaign must be joined first are unverified.
- **Lazada:** AccessTrade `v1/datafeeds` (no keyword parameter) or the Lazada Affiliate API (approval needed). Since Lazada's own JSON search already works (Q1), neither is critical.

### Cited Findings
**Shopee**
- The Content Egg docs list affiliate.shopee.vn as a supported region: "open the 'Open API' section from your homepage… create or view your App ID and API Key". They say keyword search returns up to 50 results with title, image and current price. [F] — [Content Egg Shopee module](https://ce-docs.keywordrush.com/modules/affiliate/shopee)
- Shopee SG help lists "Get Shopee, Brand & Product Offer Lists", "Get Short Link" and "Conversion & Validated Reports". It gives no eligibility rules or rate limits. [F] — [Shopee SG API Access](https://help.shopee.sg/10/article/191702-API-Access)
- **Query and field names (Brazil-based wrapper, v4.1, 2026-06-30)**:
  - Queries: `productOfferV2`, `shopOfferV2`, `shopeeOfferV2`, `listItemFeeds`/`getItemFeedData`.
  - Fields: itemId, shopId, name, price, priceMin, priceMax, discountPct, sales, rating, shopName, shopType, commissionRate, offerLink.
  - Sort: relevance, sales or price.
  - Auth: AppID + Secret with HMAC-SHA256. Error 10030 means rate-limited.
  - Approval on BR: "manual… about 5-15 days".

  [F] — [Apify viralanalyzer/shopee-affiliate-products](https://apify.com/viralanalyzer/shopee-affiliate-products). The VN GraphQL host and VN rate limits were not found.
- **VN affiliate program eligibility**: an active Shopee account plus a public channel. KOL thresholds are 5k (TikTok/YouTube) or 10k (Facebook/Instagram) followers; KOCs have no minimum. Review takes 3–5 days. [S] — [Shopee VN affiliate conditions](https://shopee.vn/affiliate/dieu-kien-hop-tac-chuong-trinh-tiep-thi-lien-ket-cua-shopee-viet-nam-update-18-08-2023/), [Shopee blog](https://shopee.vn/blog/cach-dang-ky-tiep-thi-lien-ket-shopee/)

**AccessTrade Vietnam**
- **Auth**: `Authorization: Token <key>`, with the key taken from `pub.accesstrade.vn/accounts/profile`. [F] — [AccessTrade auth](https://developers.accesstrade.vn/api-publisher-vietnamese/authentication.md)
- **TikTok Shop product search v2** [F] — [AccessTrade TikTok product search v2](https://developers.accesstrade.vn/api-publisher-vietnamese/tich-hop-api-publisher-at-cho-chien-dich-tiktok-shop/version-2-updated-version/tiktok-product-search-v2)
  - Endpoint: `GET https://api.accesstrade.vn/v2/tiktokshop_product_feeds`
  - Params: `title_keywords`, `sort_field` (RECOMMENDED, BEST_SELLERS, LOW_PRICE, …), `limit`, `page_token`, `product_ids`.
  - Returns: `sales_price` min/max, `original_price` min/max, `units_sold` (sometimes missing), `shop.name`/`id`, `detail_link`, `commission.rate`.
  - **No rating field.**
- **Datafeeds** [F] — [AccessTrade datafeeds](https://developers.accesstrade.vn/api-publisher-vietnamese/lay-thong-tin-datafeeds.md)
  - Endpoint: `GET https://api.accesstrade.vn/v1/datafeeds`
  - Filters: campaign, domain, price/discount, update_from/to, limit ≤ 200. **No keyword parameter.**
  - Fields: product_id, sku, name, cate, url, aff_link, price, discount, discount_rate, update_time.
  - The only example is lazada.vn.
- **Docs index**: TikTok Shop is the only marketplace-specific integration, with no Shopee- or Tiki-specific pages. [F] — [AccessTrade llms.txt](https://developers.accesstrade.vn/llms.txt)

**Lazada and TikTok official**
- The Lazada Affiliate API uses an app key/secret with HMAC-SHA256 and needs a Lazada Affiliate account, not a seller account. [S] — [API2Cart blog](https://api2cart.com/api-technology/lazada-api/)
- Lazada Affiliates terms (2023) — [terms](https://terms.alicdn.com/legal-agreement/terms/platform_service/20230406232247688/20230406232247688.html)
- TikTok announced Shop affiliate APIs for developers in 2024. VN availability and approval time were not found. [S] — [TikTok developers blog](https://developers.tiktok.com/blog/2024-tiktok-shop-affiliate-apis-launch-developer-opportunity)

### Inferences
- **Day-1 action:**
  1. Register an AccessTrade publisher account and test `tiktokshop_product_feeds` with `title_keywords=iphone 15`.
  2. Ask the team whether anyone already has Shopee Affiliate with Open API enabled. If yes, wire up `productOfferV2` (keyword) as the Shopee source. If no, apply anyway, but design Shopee as "websosanh reference + user screenshot" until approval arrives.
- **Affiliate links:** affiliate APIs return commission-bearing links. Disclose this in the UI ("link tiếp thị liên kết") to keep the recommendation agent credible with judges.

### Gaps
- Ecomobi was not researched.
- Shopee Open API VN endpoint, quotas and whether an itemId lookup exists (useful for the by-link path) were not found.
- AccessTrade signup and approval time and Tiki/Shopee datafeed coverage were not verified.
- Lazada Affiliate API field list and approval time were not found (official docs not read).

## Q4. Managed scraping APIs: VN support, cost for about 5k requests over 2 weeks, reliability

### Takeaway
- **For Shopee, paid scrapers exist but are fragile.** Several Apify Shopee actors are flagged broken, deprecated or under maintenance, and one falls back to data without prices. Bright Data's Shopee scraper lists about $0.75/1k records. [S]
- **Cost:** for 5k requests, roughly **$4–50** depending on vendor, before plan minimums.
- **Generic proxy APIs** (ScraperAPI, ScrapingBee, Zyte): VN geotargeting sits on higher tiers or is unclear, and JS rendering plus premium proxy credits multiply the cost 5–75×.
- **Not needed for Tiki and Lazada**, which already work directly.
- **Unattended risk:** any of these is a third-party dependency for an 8-day frozen deploy, so wrap it behind a timeout and a cache.

### Cited Findings
- **Apify Store API** (`GET api.apify.com/v2/store?search=…`, queried 2026-11-29):

  | Search | Actor | Price | Total users |
  |---|---|---|---|
  | Tiki | dtrungtin/tiki-scraper | $0.05/start + $0.005/item | 24 |
  | Tiki | realletoangt/tiki-scraper | $0.0015/item | 3 |
  | Lazada | lergassy/lazada-scraper | not shown | 241 |
  | Lazada | fatihtahta/lazada-scraper | not shown | 670 |
  | Lazada | herus13/lazada-scraper | $0.005/product | 59 |
  | TikTok Shop | unseenuser/TikTok-Shop-Scraper | $0.0045/item | 2,664 |
  | TikTok Shop | pratikdani/tiktok-shop-search-scraper | $0.002/start (per-result price not returned) | 2,951 |
  | TikTok Shop | devcake/tiktok-shop-data-scraper | $0.002/item | 632 |
  | TikTok Shop | cunning_soil/tiktok-shop-product-scraper-mobile-api | $0.05/start + $0.01/item | 743 |

  Whether these TikTok actors support the VN region was not checked. Sources: [Apify store API tiki](https://api.apify.com/v2/store?search=tiki&limit=6), [lazada](https://api.apify.com/v2/store?search=lazada&limit=6), [tiktok shop](https://api.apify.com/v2/store?search=tiktok%20shop&limit=6)
- **Apify Shopee actors** [S]: dtrungtin/shopee-scraper (VN, $10/1k; a login-required variant exists), crawlerbros ($3/1k, notes say to use a target-market proxy), xtracto (from $5/1k), devcake ($4/1k, "under maintenance"), mlg14 ($0.30/1k, falls back to the Taiwan sitemap with **no prices** when blocked). — [dtrungtin](https://apify.com/dtrungtin/shopee-scraper), [crawlerbros](https://apify.com/crawlerbros/shopee-scraper), [mlg14](https://apify.com/mlg14/shopee-scraper.md), [devcake](https://apify.com/devcake/shopee-products-scraper/pricing)
- **Bright Data** Shopee Web Scraper API: from $0.75/1k records, pay per delivered record, with a free tier. VN coverage not confirmed. [S] — [Bright Data Shopee](https://brightdata.com/products/web-scraper/shopee)
- **Oxylabs** e-commerce Scraper API: about $2.80/1k on a $49 plan (page dated 2024). It has a Shopee page but shows no Shopee-specific price. [S] — [Oxylabs pricing](https://oxylabs.io/products/scraper-api/ecommerce/pricing)
- **ScraperAPI pricing page** [F] — [ScraperAPI pricing](https://www.scraperapi.com/pricing/)
  - Plans: Hobby $49/month for 100k credits; Startup $149 for 1M. Both have geotargeting "US & EU only". Business $299 for 3M is "Global".
  - Multipliers: standard page 1 credit; Cloudflare/Datadome/PerimeterX bypass +10 credits. JS-render and premium multipliers are not stated.
  - Trial: 5,000 credits for 7 days, but the FAQ also mentions a free plan with 1,000.
  - Vietnam is not mentioned.
- **Zyte API** [F] — [Zyte pricing](https://www.zyte.com/pricing/)
  - Pay-as-you-go: $0.13–$1.27 per 1k HTTP responses, $1.01–$16.08 per 1k browser-rendered.
  - Trial: $5 free credit for 30 days. Commitment tiers run $100–$500/month.
- **ScrapingBee credits**: plain 1, JS 5, premium proxy 10, premium + JS 25, stealth 75. Country selection needs premium. Hobby: about $19/month for 75k credits. [S] — [ScrapingBee pricing](https://www.scrapingbee.com/pricing/)

### Inferences
- **Estimated cost of 5k Shopee requests** (our arithmetic from the listed prices):

  | Vendor | Estimate |
  |---|---|
  | Bright Data | about $4 |
  | Apify Shopee actors | $15–50 |
  | Zyte, browser-rendered | $5–80 |
  | ScrapingBee, premium + JS | 125k credits, above Hobby |
  | ScraperAPI | needs the $299 tier for non-US/EU geo |

  These are cheap enough, but they are unverified for VN, latency is unmeasured (actor runs typically take seconds to minutes), and actor breakage is common.
- **Legality:** these services move the ToS question to the vendor but do not remove it. For a contest product, prefer affiliate APIs, and use a paid scraper only as an explicit, labeled fallback.

### Gaps
- None of these vendors were tested live (no accounts).
- Latency and VN success rates were not measured.
- Bright Data and Oxylabs Lazada/Tiki dataset prices were not found.
- Ecomobi, SearchAPI.io and the residential-proxy $/GB price were not researched.

## Q5. Headless browser (Playwright + stealth) for Shopee from a datacenter IP

### Takeaway
It is not viable within the task's constraints.
- **Shopee's `api/v4`** needs a browser-computed anti-fraud header (`af-ac-enc-dat`). Several 2025–2026 scraper authors say keyword search and reliable access need a **logged-in session**, often with VN residential proxies.
- **Out of scope by the task's own rules:** login and captcha bypass are both excluded, and the earlier plain-HTTP test already returned an empty shell plus a 403. A datacenter IP (AWS) is the worst case.
- **No independent 2025–2026 datacenter-IP success report was found.**

### Cited Findings
- Prior test (2026-11-28): Shopee PDP returned a 166 KB empty SPA shell, and `api/v4/pdp/get_pc` returned 403 `{"error":90309999}`. — [technical_feasibility.md Q1](../Kiểm%20chứng%20ý%20tưởng%20MoMo%20Tech%20Contest/technical_feasibility.md)
- `af-ac-enc-dat` is an anti-fraud token with "no known public reverse-engineering" according to an actor author. Another actor says the frontend recomputes it on every request and relies on a logged-in session. [S] — [makework36 actor](https://apify.com/makework36/shopee-scraper-api.md), [dtrungtin login-required](https://apify.com/dtrungtin/shopee-scraper-login-required)
- A 2026 guide recommends a persistent Playwright profile with a manual login reused across runs. [S] — [dev.to ipfoxy guide](https://dev.to/ipfoxy/shopee-data-scraping-2026-the-complete-step-by-step-guide-34bn)
- Proxy vendors claim Shopee has aggressive IP tracking and captchas, and recommend residential/VN proxies. These are marketing claims. [S] — [SOAX](https://soax.com/blog/scrape-shopee), [ScrapeOps](https://scrapeops.io/websites/shopee/)
- An older Apify issue reports "cannot scrape from shopee.vn at all". [S] — [lukass/shopee-scraper issues](https://apify.com/lukass/shopee-scraper/issues/closed)
- TikTok Shop VN returned a "Security Check" page in the prior test. TikTok robots disallows `/shop/view/product/` and blocks ClaudeBot and GPTBot. — [TikTok robots](https://www.tiktok.com/robots.txt)

### Inferences
- **Shopee and TikTok inputs**, in priority order:
  1. Parse the URL for shop_id, item_id and the title slug.
  2. Use the affiliate APIs (Q3), if approved.
  3. Show the websosanh reference price (Q2).
  4. Ask the user for a screenshot and extract it with a VLM.
- Building a stealth browser farm with residential proxies is a multi-day project with ToS risk, and it would break during the unattended week. Skip it.

### Gaps
- No hands-on headless test was run, because it would violate the no-login/no-bypass constraints and Playwright is not installed.
- Residential proxy $/GB and Viblo/tinhte reports were not researched.

## Q6. Normalized product record, caching/freshness, rate limiting and fallback

### Takeaway
- **Data model:** one flat `Offer` record per (source, item, variant), plus `source_tier` and `price_confidence` fields so the agent can say how sure it is.
- **Cache:** key on canonical URL or (source, query). TTLs: 15–30 min for marketplace prices, 2–6 h for retailer PDPs, 6–12 h for aggregator references and reviews.
- **Limits:** a per-host token bucket honoring robots crawl-delay (TGDĐ 5 s, Pharmacity 20 s), a 3–4 s fetch timeout, and serve-stale-on-error.
- **Fallbacks:** a user screenshot + VLM fallback, plus prerecorded fixtures for the demo queries.

### Cited Findings
- **Fields available server-side** (from the Q1 tests), which drive the schema:
  - JSON-LD: `Offer.price`, `priceCurrency`, `availability`, `priceValidUntil` (TGDĐ/ĐMX/FPT/BHX), `seller.name`, `AggregateRating.ratingValue/reviewCount`, `OfferShippingDetails`, `WarrantyPromise`, `MerchantReturnPolicy`, `sku`, `brand`.
  - Tiki JSON: `original_price`, `discount_rate`, `quantity_sold`, `is_from_official_store`, `tiki_verified`, `freeship_campaign`, `inventory_status`.
  - Lazada JSON: `originalPrice`, `discount`, `ratingScore`, `review`, `sellerName`, `inStock`, `isSponsored`, `location`.

  Sources: [ĐMX PDP](https://www.dienmayxanh.com/tu-lanh/samsung-inverter-406-lit-rt42cg6584b1sv), [Tiki search API](https://tiki.vn/api/v2/products?q=iphone%2015%20128gb&limit=5&page=1), [Lazada ajax](https://www.lazada.vn/catalog/?q=iphone+15+128gb&ajax=true)
- **`priceValidUntil`**: TGDĐ/ĐMX publish 2026-12-29 (30 days ahead), while FPT and BHX show 2026-11-28, already past on the test date. So the field is not a reliable freshness signal. — [TGDĐ PDP](https://www.thegioididong.com/dtdd/iphone-15), [FPT PDP](https://fptshop.com.vn/dien-thoai/iphone-15)
- **Crawl-delay**: TGDĐ 5 s, Pharmacity 20 s. — [TGDĐ robots](https://www.thegioididong.com/robots.txt), [Pharmacity robots](https://www.pharmacity.vn/robots.txt)
- **Measured latencies** (Q1 table): marketplace JSON 0.15–0.6 s; retailer PDPs 0.1–1.5 s (FPT and Nguyễn Kim pages are 0.4–2 MB); websosanh about 0.9 s.
- **Claude vision pricing**: about $1.3 per 1k one-megapixel images on Haiku 4.5. — [Claude Vision docs](https://platform.claude.com/docs/en/build-with-claude/vision) (from the earlier note)

### Inferences
**Normalized `Offer` record** (Python dataclass or JSON; nullable unless marked):
```
offer_id            str   # sha1(source|item_id|variant_id) - required
source              str   # tiki|lazada|shopee|tiktok|tgdd|dmx|cellphones|fptshop|hoangha|phongvu|gearvn|nguyenkim|hasaki|bhx|pharmacity|longchau|websosanh|user_screenshot
source_tier         str   # api_json | jsonld_ssr | aggregator_ref | affiliate_api | paid_scraper | vlm_screenshot | fixture
url                 str   # canonical, tracking params stripped - required
title               str   # required
brand, model        str   # model normalized: "iphone 15", "rt42cg6584b1sv"
variant             str   # "128GB / Đen"; one record per variant when the PDP lists ProductGroup variants (TGDĐ does)
category            str
price               int   # VND, the price the buyer pays before vouchers - required
list_price          int   # original_price / originalPrice / NK price vs finalPrice
discount_pct        float # computed when both present
currency            str   # "VND"
shipping_fee        int|null    # rarely visible server-side; null = unknown, never 0 by default
free_shipping       bool|null   # Tiki freeship_campaign, retailer copy
vouchers_visible    list[str]   # text badges only; not applied to price
in_stock            bool|null   # schema availability / inventory_status / inStock
seller_name         str
seller_type         str   # official_retailer | mall_official | marketplace_verified | marketplace_3p | unknown
rating              float|null
review_count        int|null
sold_count          int|null    # Tiki quantity_sold.value; Lazada not in search JSON
warranty            str|null    # WarrantyPromise / text
is_sponsored        bool        # Lazada isSponsored, websosanh ads-badge
match_score         float       # 0..1 vs the user's query/model (relevance filter)
price_confidence    str   # live (fetched <TTL) | cached | reference (aggregator) | user_provided
fetched_at          str   # ISO-8601 +07:00 - required
expires_at          str
raw_ref             str   # cache key for the raw payload (debugging)
```

**TTLs and request policy**

| Data | TTL | Why |
|---|---|---|
| Marketplace price/stock (Tiki, Lazada, affiliate APIs) | 15–30 min | Flash sales change prices intraday |
| Retailer PDP price (chains) | 2–6 h | Chains change prices about daily; price-valid fields unreliable |
| Search result lists | 30–60 min | Query → list of candidate URLs only |
| Aggregator reference (websosanh) | 6–12 h | Already stale by design |
| Reviews / rating aggregates | 12–24 h | Slow-moving |
| Static (title, brand, specs, images) | 7 days | — |
| Failures (403/challenge) | 30 min negative cache | Stop hammering a blocked host |

- **Rate limiting:** a per-host token bucket of at most 1 request every 5 s, raised to the robots crawl-delay where stated (TGDĐ 5 s, Pharmacity 20 s). Allow 1 in-flight request per host; total fan-out per user query of at most 8 hosts in parallel; timeout 3–4 s per fetch. On timeout or error, **serve stale cache** with `price_confidence=cached`. Rough load: a query touches about 6 hosts, so 500 judge queries over 8 days stays well under 100 requests per host per day.
- **Matching before comparison:** normalize the model and storage tokens, reject accessory keywords, and keep offers within [0.4×, 1.6×] of the median of official-retailer prices. Show "giá thấp bất thường" (abnormally low price) warnings instead of silently dropping outliers, since they double as a scam signal.
- **Recommended tiers**, all behind one `get_offers(query|url)` tool:
  1. **Tier 0, fixtures.** Prerecorded JSON for about 20 demo products/URLs, used if live fetches fail.
  2. **Tier 1, live direct.** Tiki and Lazada JSON search/PDP; retailer PDP JSON-LD by link; GearVN/Nguyễn Kim/ĐMX search.
  3. **Tier 2, discovery.** websosanh `/s/<q+with+plus>` for merchants not searchable directly (CellphoneS, FPT, Hoàng Hà, BHX, Shopee). Retailer prices are then re-confirmed by fetching the PDP. Resolve the PDP URL from a prebuilt per-retailer category index (category pages fetched on a TTL and stored as title→URL; verified for TGDĐ, FPT and Hoàng Hà, not for CellphoneS) or from sitemaps (BHX). Shopee prices stay labeled "reference".
  4. **Tier 3, legitimate APIs.** Shopee Affiliate `productOfferV2` and AccessTrade TikTok feed, if approved by 02/12; feature-flagged.
  5. **Tier 4, user screenshot + VLM.** Used for Shopee/TikTok links and any blocked host (Guardian), and stored as `source_tier=vlm_screenshot`.
  6. **Optional Tier 5, paid scraper.** Off by default, budget-capped.
- **Operations for the freeze:** pin parser selectors to JSON-LD (more stable than CSS), log per-source success rate to CloudWatch, and expose a `/health` page listing the last success per source. Disabling a source must be possible via config or an SSM parameter without a code change.

### Gaps
- Shipping fees and voucher-adjusted prices are mostly not available server-side (they need an address or login), so `shipping_fee` will usually be null.
- TTL values are reasoned defaults, not measured price-change rates.
- The VLM extraction accuracy on VN screenshots is still unmeasured (carried over from the earlier note).
