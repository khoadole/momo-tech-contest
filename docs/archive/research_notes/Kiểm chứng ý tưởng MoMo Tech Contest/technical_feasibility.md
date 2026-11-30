# Technical feasibility: link-based scam checker for Vietnamese e-commerce (+ optional MoMo test payment)

All hands-on tests ran on 2026-11-28 from this machine: Vietnamese residential IP, Viettel (AS7552, `dynamic-ip-adsl.viettel.vn`, Ho Chi Minh City, per `curl https://ipinfo.io/json`). Probes used a Chrome desktop User-Agent and low volume (1 request per URL, about 1.5 s apart, GET only, no login, no captcha solving). Scripts: `/tmp/claude-1000/-home-cxview-data-khoa-do-randomshit-momo-tech-contest/81200ff8-3310-407d-9a11-d8de9e64882f/scratchpad/feasibility/scripts/probe.py` (requests, parses title/OG/JSON-LD/price hints), plus `tiki.py`, `momo_create.py` and `get.py` in the same folder. Downloads were kept as untrusted data in `/tmp/claude-1000/-home-cxview-data-khoa-do-randomshit-momo-tech-contest/81200ff8-3310-407d-9a11-d8de9e64882f/scratchpad/feasibility/dl/`. **The scratchpad is ephemeral (session-scoped)**, so copy `probe.py` into the repo before day 1 if you want to rerun it from AWS.

**Main caveat:** the deployed product will run from AWS datacenter IPs, not a VN residential IP. Anti-bot systems usually treat those more harshly. Every "works" below is "works from a VN residential IP" until the team reruns `probe.py` from the target AWS region (see Gaps in Q1).

## Q1. Can we fetch product data server-side from Shopee, Lazada, Tiki, TikTok Shop and small shops?

### Takeaway
Lazada and Tiki worked without a browser: Lazada returns full SSR HTML with OG and JSON-LD, and Tiki's public JSON API returns price, rating, sold count and seller. The small and mid-size shops tested (one Sapo/Bizweb store, 2 pages, plus Coolmate) return SSR HTML with OG `product` tags. Shopee returned only an empty JS shell, its v4 API returned 403, and TikTok Shop returned a "Security Check" page. For those two the only reliable inputs are the URL itself (Shopee URLs carry shop_id, item_id and a title slug) or something the user provides (a screenshot or pasted text).

### Cited Findings
Results of our own tests (date 2026-11-28; command `python3 -I scripts/probe.py <URL>` unless noted):

**Shopee.vn** (product URLs taken from the official sitemap `https://sitemap.shopee.vn/sitemap.items.typeA1-11035825-1.xml.gz`, which robots.txt lists: [robots](https://shopee.vn/robots.txt))
- 4 product URLs plus the short form `https://shopee.vn/product/533212983/25601527289` all returned **HTTP 200 with the same 166,169-byte SPA shell**: empty `<title>`, no OG tags, no JSON-LD, no price, 0 characters of visible text. The word "captcha" appears only inside the JS bundle references, so this is not a captcha page but a client-rendered shell. Example tested: [LCAION … i.533212983.25601527289](https://shopee.vn/product/533212983/25601527289)
- `GET https://shopee.vn/api/v4/pdp/get_pc?item_id=25601527289&shop_id=533212983`, `/api/v4/item/get?...` and `/api/v4/shop/get_shop_detail?shopid=533212983` (curl) all returned **HTTP 403** with body `{"error":90309999,"action_type":2,"is_login":false,"redirect_to_error_page":true}` in about 0.22 s. — [tested endpoint](https://shopee.vn/api/v4/pdp/get_pc?item_id=25601527289&shop_id=533212983)
- Shopee robots.txt `User-Agent:*` disallows `/cart/`, `/checkout/`, `/user/`, `/order/`, `*-i.*/similar`, `/find_similar_products/` and more, but does not disallow product pages `*-i.{shop}.{item}`. — [Shopee robots.txt](https://shopee.vn/robots.txt)
- Usable without scraping: the product URL pattern `…-i.{shop_id}.{item_id}` and the percent-encoded slug (the product title) can be parsed from the link itself. Observed in the sitemap URLs above.

**Lazada.vn** (4 product URLs taken from the homepage `https://www.lazada.vn/`, HTTP 200, 471,769 B)
- All 4 returned **HTTP 200, 260–290 KB SSR HTML, in 0.26–1.40 s**, with `<title>`, `og:title`, `og:type=product`, `og:description`, `og:image`, a JSON-LD `Product` (name, image, category, brand, sku, `offers.url`, `offers.availability`) plus `BreadcrumbList`, and the price in visible text (for example "234.000 ₫"). — [pdp-i101088738-s101257489](https://www.lazada.vn/products/pdp-i101088738-s101257489.html), [pdp-i150505290-s158177599](https://www.lazada.vn/products/pdp-i150505290-s158177599.html), [pdp-i211589279-s264850571](https://www.lazada.vn/products/pdp-i211589279-s264850571.html), [pdp-i246452966-s316699339](https://www.lazada.vn/products/pdp-i246452966-s316699339.html)
- The JSON-LD `offers.seller.name` was an empty string and `aggregateRating` was missing. `sellerId` (for example `16440`) is in the inline scripts. Seller name and rating are hydrated by JS, so they are missing from the server HTML. — [same page](https://www.lazada.vn/products/pdp-i101088738-s101257489.html)
- Lazada robots.txt only disallows login, signup and `/undefined/` paths, and explicitly allows GPTBot, OAI-SearchBot and ChatGPT-User. — [Lazada robots.txt](https://www.lazada.vn/robots.txt)

**Tiki.vn**
- With **curl**, every Tiki URL returned **403** (robots.txt returned a 58 KB WAF block page with a "Log ID/TraceID", the homepage returned 403 with 0 B, `api/v2/products/{id}` returned 403). This held with the default curl UA, the Chrome UA and a `python-requests` UA, over both HTTP/1.1 and HTTP/2. — [tiki.vn](https://tiki.vn/)
- With **Python requests** from the same IP, the same URLs returned **200**. We observed this but did not verify why; treat the access path as fragile.
  - `GET https://tiki.vn/api/v2/products/44812540` returned 200 JSON (13 KB) in 0.11 s, with keys including `id, sku, name, url_path, short_url, price, list_price, original_price, discount_rate, rating_average, review_count, favourite_count, inventory_status, badges…`. — [Tiki product API](https://tiki.vn/api/v2/products/44812540)
  - `GET https://tiki.vn/api/personalish/v1/blocks/listings?limit=4&category=1789&page=1` returned 200. Then 4 calls to `api/v2/products/{id}` each returned 200 in about 0.15 s, for example `278628866`: name "Apple iPhone 17 Pro Max", price 32,500,000, rating 5, reviews 76, `quantity_sold` 6379, seller "Tiki Trading" (id 1, store_id 40395). — [Tiki listing API](https://tiki.vn/api/personalish/v1/blocks/listings?limit=4&category=1789&page=1), [product page](https://tiki.vn/apple-iphone-17-pro-max-p278628866.html)
  - `GET https://tiki.vn/api/shopping/v2/widgets/seller?seller_id=1&mpid=…&spid=…&platform=desktop&version=3` returned 200 with seller `avg_rating_point` 4.676, `days_since_joined` 3434, `is_official` true, `review_count` 5,609,373, `store_level` "OFFICIAL…". **`days_since_joined` and `is_official` are direct scam signals.** — [Tiki seller widget](https://tiki.vn/api/shopping/v2/widgets/seller?seller_id=1&mpid=278628812&spid=278628812&platform=desktop&version=3)
  - The product HTML `…-p44812540.html` returned 200 (248 KB) with title, OG, and JSON-LD `['Product','Book']` plus `Store`, `Organization`, `OfferShippingDetails` and `MerchantReturnPolicy`, plus `__NEXT_DATA__`, and a price of 226,575. — [Tiki product page](https://tiki.vn/how-to-master-skills-for-the-toefl-ibt-writing-basic-kem-1-dia-cd-tai-ban-p44812540.html)
- Tiki robots.txt: curl got 403, but Python requests returned 200 (2,850 B). `User-agent: *` disallows `/api/v2/me/`, `/api/v2/reviews/writable`, `/top/` and many spam search patterns. It **does not disallow** `/api/v2/products/` or `/api/personalish/`, and it lists `Sitemap: https://tiki.vn/clover/sitemap_index.xml`. The endpoints remain undocumented internal APIs, and robots.txt is not a ToS grant. — [tiki.vn/robots.txt](https://tiki.vn/robots.txt)

**TikTok Shop (VN)**
- `https://www.tiktok.com/shop/vn` redirected (301) to `https://shop.tiktok.com/vn`. That page and `https://shop.tiktok.com/vn/c` returned **HTTP 200 but a 5.5 KB "Security Check" page** (title "Security Check", 14 characters of visible text). — [shop.tiktok.com/vn](https://shop.tiktok.com/vn)
- We did **not** test any product-level TikTok Shop URL: web searches did not surface a public VN PDP URL. Only the landing pages were tested.
- TikTok robots.txt disallows `/shop/view/product/` for `User-agent: *` and disallows everything for ClaudeBot, GPTBot, CCBot, Bytespider and others. — [TikTok robots.txt](https://www.tiktok.com/robots.txt)

**Small and generic Vietnamese shops (Sapo/Bizweb, custom)**
- `drcpu.com.vn` (a Sapo store listed in a [Sapo case study](https://www.sapo.vn/khach-hang-sapo-web/Dr-CPU-Beauty)): 2 product pages returned **200 in 0.4–0.5 s** with `og:type=product`, `og:title`, `og:image` and `og:price:amount` (value `0`, meaning price on contact), no JSON-LD, and SSR text of about 5 K characters. — [AP35](https://drcpu.com.vn/ap35-dr-stemcell-perfecta), [AP36](https://drcpu.com.vn/ap36-bright-albutin-ampoules)
- `coolmate.me` (a mid-size D2C brand): 200 in 1.9 s, 550 KB, `og:type=product`, `og:price:currency=VND`, price in text ("500.000đ"), no JSON-LD. — [Coolmate product](https://www.coolmate.me/product/ao-dai-tay-the-thao-logo-active-slim)
- `myphamgardenshop.vn/bang-keo-ca-nhan` returned 200 but is a **category** page (`og:type=website`), so it is not counted as a product probe. — [Garden Shop](https://myphamgardenshop.vn/bang-keo-ca-nhan)
- `mykingdom.com.vn` homepage returned **403** to curl, and `bitis.com.vn/products.json` returned 404. — [mykingdom](https://www.mykingdom.com.vn/)

### Inferences
- A 3-day build can support Lazada and Tiki with plain HTTP (requests plus an HTML parser, no headless browser), and small shops with an OG/JSON-LD extractor. Shopee and TikTok need a different input path: parse the URL, and accept a pasted screenshot or text from the user.
- Shopee's v4 API 403s are probably the anti-bot layer rejecting requests that lack the browser-generated security headers. That is unverified; we did not inspect the headers.
- Shopee and TikTok Shop together reportedly hold about 93% of Vietnamese online retail (VnExpress tag page, search snippet only, Aug 2024: [VnExpress](https://e.vnexpress.net/tiktok-shop/tag-1524224.html)), so they are likely the most common links that judges paste, so the demo should have a "this platform blocks automated reading, upload a screenshot instead" path that works on day one.
- Because the build is frozen for 8 days, a pre-recorded fixture (cached JSON per demo URL) should back every live fetch, so the demo keeps working if a WAF starts blocking the AWS IP.

### Gaps
- Not tested from AWS datacenter IPs. Lazada and Tiki may block or captcha AWS ranges. Rerun `probe.py` from the actual AWS region on day 1.
- No TikTok Shop product URL was tested.
- Small-shop sample is below the requested 3–5: only one Sapo store (2 product pages) plus Coolmate succeeded. No Haravan product page was tested successfully: bitis.com.vn exposed no product links in its static HTML and `products.json` returned 404.
- We did not test Shopee with a headless browser. That would likely trigger the same anti-bot checks, and running it from a server would be at or past the ToS line.
- We did not read the full Terms of Service of Shopee, Lazada or Tiki. robots.txt is not a ToS grant.

## Q2. Is a screenshot + vision-LLM fallback realistic?

### Takeaway
Yes, as a **user-uploaded** screenshot (the user screenshots the Shopee or TikTok app and uploads it). Server-side screenshotting of Shopee or TikTok is not realistic, because a headless browser hits the same anti-bot walls (Q1) and is the ToS-risky path. Image cost is modest. By the documented formula, a 1080×2400 phone screenshot is about 1,456 visual tokens on the standard tier (downscaled to about 706×1568) or about 3,354 on the high-res tier (not resized). That works out to about $1.5 per 1,000 images on Haiku 4.5 ($1/M) up to about $13 per 1,000 on Opus 5.5 high-res ($4/M), as our computation, not a doc figure. Latency is unmeasured.

### Cited Findings
- Claude bills images as `⌈width/28⌉ × ⌈height/28⌉` visual tokens. The standard tier is capped at a 1,568 px long edge and 1,568 tokens. The high-res tier (Claude 4.7 and later) is capped at 2,576 px and 4,784 tokens. A 1000×1000 image costs 1,296 tokens, and a 1920×1080 image costs 1,560 tokens (standard) or 2,691 (high-res). — [Claude Vision docs](https://platform.claude.com/docs/en/build-with-claude/vision) (fetched 2026-11-28)
- Docs example: about $1.30 per 1,000 1-MP images on Claude Haiku 4.5 at $1/M input tokens, and about $5.18 per 1,000 on Claude Opus 5.5 at $4/M (high-res tier). The docs advise downsampling to cut tokens and latency, and warn that heavy JPEG compression hurts text legibility. — [Claude Vision docs](https://platform.claude.com/docs/en/build-with-claude/vision)
- On Amazon Bedrock, images must be sent as base64, with a 5 MB per-image limit and a lower total request size. — [Claude Vision docs, platform notes](https://platform.claude.com/docs/en/build-with-claude/vision)
- AgentCore Browser tool: 1 vCPU/4 GB per session and 1,000 concurrent sessions per account by default. A managed browser exists, but it does not change how Shopee or TikTok treat the AWS egress IP. — [AgentCore quotas](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html)
- Observed: Shopee serves an empty shell to non-JS clients, and TikTok serves a "Security Check" page (Q1 tests, 2026-11-28).

### Inferences
- The recommended input UX is: paste a link, and if the platform is Shopee or TikTok (or the fetch fails), ask for a screenshot of the product page plus the seller page. One vision call can then extract price, shop name, rating, sold count, "Mall/Official" badges, and account details in chat.
- Vision extraction from VN-language screenshots should be tested on 10–20 real screenshots on day 1. Accuracy for Vietnamese diacritics and price formats (for example "₫1.234.000") was not measured.

### Gaps
- No measured vision-call latency or accuracy on Vietnamese e-commerce screenshots: no API keys were available on this machine.
- Bedrock's exact per-request image size limit was not looked up.

## Q3. Which free or cheap scam-signal sources work programmatically?

### Takeaway
What works well for free: **RDAP for .com and other gTLDs** (0.3 s), **crt.sh** for certificate history as a domain-age proxy that also works for .vn (but slow, 1.2–30 s), the **ChongLuaDao blocklist via a GitHub mirror** (34,467 entries, VN-focused, but possibly stale), and the **PhishTank dump** (42K entries, weak VN coverage). Blocked or unusable: .vn WHOIS/RDAP (no RDAP; the VNNIC web form has reCAPTCHA), tinnhiemmang.vn (web form with reCAPTCHA, no API), checkscam-type bank-account blacklists (no API found), and the URLhaus file exports (Auth-Key required since 2026-10-21). Google Safe Browsing and the VirusTotal Public API are both **non-commercial only**.

### Cited Findings
**RDAP / WHOIS**
- IANA RDAP bootstrap `https://data.iana.org/rdap/dns.json` (publication 2026-11-20T23:00:03Z) maps `com` to `https://rdap.verisign.com/com/v1/` and has **no entry for `vn`**. — [IANA RDAP bootstrap](https://data.iana.org/rdap/dns.json)
- Test: `curl https://rdap.verisign.com/com/v1/domain/shopthehinh.com` returned **HTTP 200 in 0.32 s**, with registration 2011-07-29T06:14:30Z, expiration 2029-07-29, registrar "MAT BAO CORPORATION", and status "client transfer prohibited". — [Verisign RDAP](https://rdap.verisign.com/com/v1/domain/shopthehinh.com)
- Test: `curl -L https://rdap.org/domain/tiki.vn` returned **HTTP 404** `"No RDAP service is available for this resource"`. — [rdap.org](https://rdap.org/domain/tiki.vn)
- IANA WHOIS for `vn` (port 43) shows an **empty `whois:` server field** and points to `https://www.vnnic.vn/`. `whois.vnnic.vn` resolves to an IPv6 address only (2001:dc8:1:2::26), so the connection from this machine failed with "Network unreachable". That failure is local, because this machine has no IPv6 route. — our query `whois.iana.org:43 "vn"` (2026-11-28); see also [IANA root DB .vn](https://www.iana.org/domains/root/db/vn.html) (not fetched)
- The VNNIC web WHOIS page `https://www.vnnic.vn/whois-information?lang=en` returned 200, and its form includes reCAPTCHA (9 "recaptcha" references). It is not a programmatic API. — [VNNIC WHOIS](https://www.vnnic.vn/whois-information?lang=en)
- The iNET (a VN registrar) whois API `whois.inet.vn/api/whois/domainspecify/...` returned **403** with "Truy cập API trực tiếp không được hỗ trợ" and points to the developer portal `https://developers.inet.vn/`. — [tested endpoint](https://whois.inet.vn/api/whois/domainspecify/drcpu.com.vn)

**crt.sh (certificate history, domain-age proxy)**
- `curl "https://crt.sh/?q=drcpu.com.vn&output=json"` returned **200, 195 certs, earliest not_before 2017-03-30, in 4.3 s**. With `&exclude=expired` it returned 0 certs (1.7 s). — [crt.sh drcpu.com.vn](https://crt.sh/?q=drcpu.com.vn)
- `curl "https://crt.sh/?q=shopthehinh.com&output=json"` returned **200, 162 certs, earliest 2018-05-02, in 30.0 s**. With `exclude=expired` it returned 2 current Let's Encrypt certs (1.2 s). — [crt.sh shopthehinh.com](https://crt.sh/?q=shopthehinh.com)

**Threat feeds**
- OpenPhish: `https://openphish.com/feed.txt` returns 302 to `raw.githubusercontent.com/openphish/public_feed/.../feed.txt`, which returned 200, **300 URLs, 0 `.vn`**. — [OpenPhish public feed](https://raw.githubusercontent.com/openphish/public_feed/refs/heads/main/feed.txt)
- URLhaus: `https://urlhaus.abuse.ch/downloads/text_online/` returned **410 Gone**: "Since 21 October 2026, abuse.ch file exports need an Auth-Key. Get a free Auth-Key at https://auth.abuse.ch/". `POST urlhaus-api.abuse.ch/v1/url/` without a key returned **401 Unauthorized**. — [URLhaus API](https://urlhaus.abuse.ch/api/)
- PhishTank: `https://data.phishtank.com/data/online-valid.json.bz2` redirects to a signed CDN URL and returned 200 (1.7 MB bz2). It holds **42,467 verified online entries, 13 with `.vn` hosts, and 23 URLs containing VN brand keywords**. Those keyword hits were mostly Shopee Brazil phishing on vercel.app/lovable.app, so the dump is not Vietnam-focused. — [PhishTank downloads](https://phishtank.org/developer_info.php)
- ChongLuaDao: `api.chongluadao.vn` has **no DNS record**. The community mirror `elliotwutingfeng/ChongLuaDao-Phishing-Blocklist` `urls.txt` returned 200 with **34,467 entries**. Substring matches: "shopee" 530, "lazada" 345, "tiki" 258, "momo" 541, "vietcombank" 80, "tiktok" 20; 909 entries end in `.vn`. The README says "updated once a day", but the **last commit was 2026-10-30**, so the mirror may be stale. — [ChongLuaDao-Phishing-Blocklist](https://github.com/elliotwutingfeng/ChongLuaDao-Phishing-Blocklist), [Ecosyste.ms entry](https://repos.ecosyste.ms/hosts/GitHub/repositories/elliotwutingfeng%2FChongLuaDao-Phishing-Blocklist)
- `curbengh/vn-badsite-filter` (sourced from api.chongluadao.vn, CC0): its hosts file returned 200 with 16,842 entries, "Updated: 2025-04-11". The README says "Update (2025-05-03): Daily update of this blocklist has been stopped due to deprecation of upstream source." — [vn-badsite-filter](https://gitlab.com/malware-filter/vn-badsite-filter), [hosts file](https://curbengh.github.io/vn-badsite-filter/vn-badsite-filter-hosts.txt)
- The chongluadao.vn homepage returned 200 (202 KB). We found no documented public API. — [chongluadao.vn](https://chongluadao.vn/)

**Tín Nhiệm Mạng / NCSC**
- `https://tinnhiemmang.vn/website-lua-dao` returned 200 (199 KB). Its forms post to `/filterObj`, `/reportFakeTarget` and `/registerTrust`, and the page includes reCAPTCHA. We found no public API. — [tinnhiemmang.vn](https://tinnhiemmang.vn/website-lua-dao)
- Press guides describe only a manual lookup on the website, or SMS "TCTM <domain>" to 156. — [VTC News](https://vtcnews.vn/cach-tra-cuu-website-lua-dao-don-gian-nhat-ar1015785.html), [Nhân Dân](https://nhandan.vn/tra-cuu-nhan-dien-website-lua-dao-post859461.html)
- The tinnhiemmang.vn portal also offers bank-account scam lookups and reporting, but no API was mentioned. (search snippet only) — [MoMo blog on checking scam account numbers](https://www.momo.vn/blog/cach-kiem-tra-so-tai-khoan-lua-dao-c198dt2856)

**Bank-account blacklists (checkscam etc.)**
- We found no documented API for checkscam.vn. It is described as a community site and Discord bot for checking Facebook links and account numbers. (search snippets only, not fetched) — [checkscam community (Discord)](https://discord.com/servers/cong-dong-cs-1375446382126563399), [Semrush overview](https://de.semrush.com/website/checkscam.vn/overview/)

**Google Safe Browsing / VirusTotal**
- Safe Browsing API v4: "There is no cost for use of this API", but it is **restricted to non-commercial use**; for commercial use Google points to Web Risk. Quota is set per project in the Console. — [Safe Browsing usage limits](https://developers.google.com/safe-browsing/v4/usage-limits)
- VirusTotal Public API: **4 requests/minute, 500/day**. "The Public API must not be used in commercial products or services." — [VirusTotal public vs premium](https://docs.virustotal.com/reference/public-vs-premium-api)

**Built-in platform signals (Q1)**
- The Tiki seller widget exposes `days_since_joined`, `is_official`, `avg_rating_point` and `review_count`. Lazada exposes brand and sellerId in SSR. Shopee exposes only IDs and the title slug in the URL. — [Tiki seller widget](https://tiki.vn/api/shopping/v2/widgets/seller?seller_id=1&mpid=278628812&spid=278628812&platform=desktop&version=3)

### Inferences
- A realistic 3-day signal set:
  1. URL/domain heuristics: lookalike brand names, free hosting such as vercel.app or blogspot, punycode.
  2. RDAP domain age for gTLDs.
  3. crt.sh first-certificate date as the age proxy for .vn, with a short timeout and a cached fallback.
  4. A local copy of the ChongLuaDao and PhishTank lists, bundled at build time.
  5. Marketplace seller signals from the Tiki API and Lazada SSR.
  6. LLM reasoning over text and screenshots for social-engineering patterns: off-platform payment, transfer to a personal account, too-good prices.
- Because code is frozen from 03/12, bundle snapshots of the blocklists into the deploy. Do not depend on a live download at request time: URLhaus moved behind a key a month ago and the chongluadao upstream API has disappeared.
- A contest demo is arguably non-commercial, but Safe Browsing and VirusTotal ToS still need a judgment call. Both are optional extras, not core signals.

### Gaps
- No programmatic source for .vn registration dates was found. VNNIC needs reCAPTCHA, and registrar APIs need an account.
- No official ChongLuaDao or NCSC API was found. Whether NCSC offers data sharing to developers is unknown.
- Safe Browsing and VirusTotal were not tested live, because no API keys were available.
- We found no programmatic VN bank-account scam blacklist.

## Q4. Can we use a MoMo test payment without organizer support?

### Takeaway
Yes for creating a test payment. MoMo's official GitHub sample repo (`momo-wallet/payment`) publishes **test credentials**, and one create request with them returned `resultCode: 0` with a `payUrl`, a deeplink and a QR link. For the default `captureWallet` type, the static payUrl HTML shows only QR-scan instructions, and `qrCodeUrl` is a `momo://` deeplink, so completing it appears to require the **MoMo Test app**. We did not inspect the JS-rendered page. MoMo's archived test instructions document **ATM (Napas) and credit-card test cards with OTP** through the `payWithATM`/`payWithCC` request types. That is a documented web flow that would not need the app, but it is **untested**.

### Cited Findings
- `developers.momo.vn` returned **403 (nginx)** to curl, Python requests and WebFetch on 2026-11-28, for `/v3/docs/payment/onboarding/test-instructions/`, `/v3/docs/payment/api/wallet/onetime/` and others. — [MoMo developers](https://developers.momo.vn/v3/docs/payment/onboarding/test-instructions/)
- Archived MoMo "Test Instructions" (Wayback snapshot 2026-08-08):
  - E-wallet testing: "kindly download MoMo Test App for payment on test environment. Uninstall MoMo app that installed on CH Play/App Store before installing test app". Password 000000, OTP 000000. A test wallet is created with any valid-prefix VN phone number, then linked to an Agribank card "9704 05XX XXXX XXXX".
  - **ATM test cards**: NGUYEN VAN A, 9704 0000 0000 0018, exp 03/07, OTP → successful; 0026 → card locked; 0034 → insufficient funds; 0042 → card limit.
  - **Credit test cards**: 5200 0000 0000 1096, 05/26, CVC 111, OTP → successful; 5200 0000 0000 1104 → failed; 4111 1111 1111 1111, 05/26, CVC 111, no OTP → successful.

  — [Wayback: MoMo Test Instructions](http://web.archive.org/web/20260808032117/https://developers.momo.vn/v3/docs/payment/onboarding/test-instructions/)
- Official sample repo `momo-wallet/payment` (last push 2023-02-15; 273 stars). `nodejs/MoMo.js` (last commit 2021-09-01) hardcodes `partnerCode "MOMO"`, `accessKey "F8BBA842ECF85"`, a secretKey, host `test-payment.momo.vn`, path `/v2/gateway/api/create`, `requestType "captureWallet"`, and a raw signature over `accessKey, amount, extraData, ipnUrl, orderId, orderInfo, partnerCode, redirectUrl, requestId, requestType` (HMAC-SHA256). `php/config.json` (2019-11-21) holds a second public test set, `partnerCode "MOMOBKUN20180529"` / `accessKey "klm05TvNBzhg7h7j"`. `php/atm/atm_momo.php` uses it with `requestType "payWithATM"` against `https://test-payment.momo.vn/v2/gateway/api/create`. — [momo-wallet/payment](https://github.com/momo-wallet/payment), [MoMo.js](https://github.com/momo-wallet/payment/blob/master/nodejs/MoMo.js), [atm_momo.php](https://github.com/momo-wallet/payment/blob/master/php/atm/atm_momo.php)
- MoMo's Postman doc page (search snippet) says to set partnerCode, accessKey and secretKey as environment variables, with test host `test-payment.momo.vn` and production host `payment.momo.vn`. — [MoMo Postman docs](https://developers.momo.vn/v3/docs/payment/api/other/postman/)
- **Our single test-env request** (2026-11-28, `python3 -I scripts/momo_create.py`, mirroring MoMo.js with amount 10000 and example.com redirect/IPN): `POST https://test-payment.momo.vn/v2/gateway/api/create` returned **HTTP 200 in 0.13 s**. The response had `resultCode 0`, `message "Successful."`, `payUrl https://test-payment.momo.vn/v2/gateway/pay?t=…&s=…`, `deeplink momo://app?action=payWithApp…`, `qrCodeUrl momo://app?…serviceType=qr…` and `deeplinkMiniApp`. — [MoMo test gateway](https://test-payment.momo.vn/v2/gateway/api/create)
- One `GET` of that payUrl returned 200 (55 KB), titled "Cổng thanh toán MoMo". The page text reads "Hướng dẫn quét mã QR … Quét mã bằng MoMo … Sử dụng App MoMo hoặc ứng dụng camera hỗ trợ QR code để quét mã", with the order ID, description, amount 10.000đ and an expiry countdown. The page also says "Đang tải dữ liệu giao dịch" (loading transaction data), so it is partly JS-rendered. We inspected only the static HTML, which showed no card option. — [test payUrl (ephemeral)](https://test-payment.momo.vn/v2/gateway/pay)
- No real payment was made, and only one create request was sent.

### Inferences
- For judges to self-test without installing the MoMo Test app, use `payWithATM` (Napas test card 9704 0000 0000 0018 plus OTP) or `payWithCC` on the web. Show the test card on the demo page. This needs one more day-1 test, because only `captureWallet` was verified.
- The documented credit-card test expiry is 05/26, which is already past on 2026-11-28 and may now be rejected. Prefer the ATM card. Its "03/07" date may be an issue date rather than an expiry (the doc labels the column "Expdate"; unverified). Verify on day 1.
- **Stability risk:** these are shared public test credentials, last touched in 2019–2021, in a sandbox nobody guarantees. MoMo can rotate them or rate-limit at any time, and the code is frozen for 8 days. Build a **mock payment fallback**: a feature flag, or an automatic switch when `resultCode != 0` or the request times out. This fits the contest FAQ, which says no MoMo sandbox is provided and teams should mock.
- IPN callbacks need a public HTTPS endpoint. For the demo, the redirect plus a `/v2/gateway/api/query` status check is simpler than relying on IPN.

### Gaps
- We did not test the `payWithATM` or `payWithCC` create or complete flow, because we were limited to a single create request.
- We could not read the live docs (403), so the test cards come from the 2026-08-08 Wayback snapshot and could have changed since.
- We did not research whether MoMo's terms allow public sample credentials in a contest product.

## Q5. Latency budget and stability for an 8-day frozen deployment

### Takeaway
Plan for a single tool-using LLM call on a fast, non-reasoning model: an *estimated* 3–10 s end-to-end, including about 1–3 s of measured parallel fetches. A 3 agents × 2 rounds design would chain at least 6 LLM turns, an *estimated* 15–40 s+, and multiply the ways it can fail. The per-turn LLM latency behind both estimates is not sourced. Reasoning-heavy "max" modes have time-to-first-token in the minutes and are unsuitable for interactive use. For an unattended 8-day freeze, the main risks are external: WAF blocks, crt.sh slowness, and changes to the MoMo sandbox or blocklists. Every external call needs a timeout and a cached or mock fallback.

### Cited Findings
- Artificial Analysis leaderboard (fetched 2026-11-28), time to first answer token: GPT-5.5 Instant (June 2026) **1.55 s**; Gemini 3.5 Flash-Lite **4.53 s** (1.7 min per benchmark task); Gemini 3.1 Pro Preview 13.55 s. Max-effort reasoning modes take 40–334 s, for example Claude Haiku 5.5 Max 205 s, Claude Sonnet 5.5 Max 231.5 s, Claude Opus 5.5 Max 334 s and GPT-6 Luna Max 63.7 s. These are measured on the Intelligence Index task set, and speed metrics are averaged over the past 5 days. — [Artificial Analysis leaderboard](https://artificialanalysis.ai/leaderboards/models), [AA models page](https://artificialanalysis.ai/models), [AA methodology](https://artificialanalysis.ai/methodology/performance-benchmarking)
- Bedrock latency-optimized inference (preview) covers only Claude 3.5 Haiku, Nova Pro and Llama 3.1 70B/405B, in us-east-1, us-east-2 and us-west-2. Requests over quota fall back to standard. — [Bedrock latency-optimized inference](https://docs.aws.amazon.com/bedrock/latest/userguide/latency-optimized-inference.html)
- AgentCore Runtime limits: synchronous request timeout 15 min, streaming 60 min, idle session timeout 15 min (adjustable), max session 8 h, payload 100 MB, new session creation 25 TPS, data plane 1,000 TPS. — [AgentCore quotas](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/bedrock-agentcore-limits.html)
- Measured tool latencies from this machine (2026-11-28):

  | Tool | Latency |
  | --- | --- |
  | Lazada product HTML | 0.26–1.40 s |
  | Tiki product API | 0.11–0.16 s |
  | Small-shop HTML | 0.4–1.9 s |
  | Verisign RDAP | 0.32 s |
  | crt.sh, current certs only | 1.2–1.7 s |
  | crt.sh, full history | 4.3–30 s |
  | GitHub raw blocklist (567 KB) | 1.0 s |
  | MoMo test create | 0.13 s |
  | MoMo payUrl | 0.96 s |

  Sources: the Q1, Q3 and Q4 tests above.

### Inferences
- Single call with tools (recommended): one model turn plans the tool calls, the tools run in parallel (about 1.5 s; cap crt.sh at about 3 s and skip it on timeout), then one final generation of about 300–600 tokens. At typical fast-model speeds that is roughly 3–10 s total. This is an estimate: the per-token output speed for the specific Claude, Gemini or GPT fast variants on Bedrock was not found in our sources.
- 3 agents × 2 rounds: at least 6 sequential model turns, plus an orchestrator merge. Even at about 2–4 s per turn that is about 15–30 s. With any reasoning mode enabled it can exceed a minute. Each extra turn is another throttle or timeout point. The Bedrock quotas on the organizer-provided accounts are unknown, so a 6-turn design consumes the quota about 6× faster per check.
- For an 8-day freeze:
  - Pin model IDs, not aliases.
  - Set hard timeouts on every external call: about 3 s for fetches and about 25 s for the LLM.
  - Cache results per URL.
  - Ship bundled blocklist snapshots and fixtures for the demo URLs.
  - Make MoMo a feature-flagged mock with an automatic fallback.
  - Add a health-check page and alarms that need no code change, such as CloudWatch alarms.
  - Avoid AgentCore idle-session pitfalls (15 min idle) by keeping the request path stateless.
- Showing a step-by-step progress UI (streaming the tool results as they arrive) hides most of the latency for judges.

### Gaps
- We have no head-to-head TTFT or output-speed numbers for non-reasoning Claude Haiku/Sonnet 5.5, Gemini Flash or GPT mini on Bedrock: Artificial Analysis pages returned only aggregate or top-ranked data through our fetcher. No model calls were measured from this machine, because no API keys were available.
- We have no data on Bedrock throttling or quotas for the organizer-provided accounts.
