# Evidence gates of @muasam (01/12/2026)

**What:** every @muasam answer carries an 8-step evidence trail (`card.steps`, built in `engine/src/momo_agent/evidence.py`
and `shop.recommend`): product understood, link check, sources, exact-product match, price, seller, reviews, verdict.
Each step has a status (`pass` / `warn` / `fail` / `skip`), a one-line summary, evidence items (value, source, link, time
read) and the rule it applied. "Mua ngay" needs every gate; otherwise the verdict is "Cần kiểm thêm" and `card.missing`
says what is missing, `card.next_checks` what the user can check before paying.

## Gates

| Gate | Pass | Not passed |
| --- | --- | --- |
| Sources | at least 1 priced offer | `fail`: later steps skipped, "Chưa đủ dữ liệu" |
| Match | at least 1 offer with the same model, capacity, tier, condition and origin, after dropping abnormally cheap ones | `fail`: later steps skipped, "Chưa đủ dữ liệu" |
| Price | chosen price read on the seller's own page (not a comparison site) | `warn`: "Cần kiểm thêm", names the confirmed fallback price |
| Seller | official (chain list or platform badge) or trust score >= 40 | `warn`: "Cần kiểm thêm" |
| Reviews | >= 3 content reviews of the matched listings, adjusted rating >= 4.0, and the sample agrees with the platform-wide rating | `warn` (too few, 3.5-4.0, or sample off by >= 0.5★) or `fail` (< 3.5 on enough reviews that agree with the platform: "Không nên mua") |
| User's link | the linked listing is in the data and is the same product | not in the data: "Cần kiểm thêm"; abnormally cheap: "Mua ở chỗ khác" if a trusted confirmed offer exists; other variant or accessory: named, not compared |

**Who set what.** Already in the code before 01/12 (team values): the match rules, the low-price outlier ratios, the
seller score, 3 content reviews, 3.5★ for "Không nên mua", the 3% and 70/100 thresholds of "Mua ở chỗ khác". Picked by
Claude on 01/12 and approved by Khuy on 01/12: 4.0★ for "Mua ngay"; the review-sample agreement gate (0.5★, platform count >= 3x
the sample); reusing 3% as the margin in which a confirmed price beats a cheaper comparison-site price; the confidence
rule; "Mua ở chỗ khác" needing a trusted offer with a confirmed price; the user's-link rules. All thresholds live in
`constants.py`; `GET /api/about` publishes every rule with its threshold and who set it.

**Why the review-sample gate.** `dataset/crawl.py` reads the first Tiki review pages with `sort=score|desc`, not a
random sample. On 01/12 the two products that came out "Không nên mua" had complaints mostly about Tiki's delivery and
returns, and the sample disagreed with the platform (kettle: 3.8★ raw on the 80 reviews read vs 4.7★ on 3,650).

**What Claude may say.** Claude never sees a rating or review quotes when the review gate is not passed. Code checks
every @muasam text Claude writes: money amounts must appear in the facts, no "đảm bảo chính hãng" or similar promise;
the verdict message also may not be stronger than the code's verdict or praise quality without enough reviews
(`room._money_ok`, `room._advisor_text_ok`). A failed check falls back to the rule-written text. @taichinh's text is not
checked.

## Why (research of 01/12, read levels in brackets)

- None of the vendor pages read (ChatGPT shopping research, Perplexity, Google AI Mode, Amazon) describes showing the
  user a full step-by-step evidence trail; Klarna and Alexa+ were not searched. The closest is Amazon requiring that
  "multiple customers share the same opinion before we generate a review highlight" [2024 page read,
  https://www.aboutamazon.com/news/amazon-ai/amazon-ai-generated-review-highlights]. ChatGPT says initial prices "may
  not be the lowest available" [help page read, https://help.openai.com/en/articles/12911370-using-shopping-research].
- A verdict gated on evidence has a precedent in FEVER's "NotEnoughInfo" label; scoring label plus correct evidence gives
  31.87% vs 50.91% for the label alone [abstract, https://arxiv.org/abs/1803.05355].
- Letting the AI abstain kept clinicians' accuracy at 64% (56% with wrong AI) but increased missed diagnoses by 18% when
  they were told it abstained [abstract, preprint, 259 clinicians, https://arxiv.org/abs/2508.07617]. Hence "Cần kiểm
  thêm" always names what is missing and what to check; it never reads as reassurance.
- Explanations "increased the chance that humans will accept the AI's recommendation, regardless of its correctness"
  [abstract, CHI'21, https://arxiv.org/abs/2006.14779]. Hence the trail is collapsed by default.
- First-person hedges ("I'm not sure, but...") reduced over-reliance [abstract, FAccT'24, 404 people, medical questions,
  exploratory analysis, https://arxiv.org/abs/2405.00623]. Hence "Mình chưa chắc, vì ...".
- Confidence from amount of evidence and agreement between sources, and no confidence level when knowledge is lacking
  [IPCC AR5 uncertainty guidance note, pages 1-4 read from a mirror copy]. Hence the review-sample gate and no
  confidence shown for "Chưa đủ dữ liệu".
- None of the sources studied shopping or Vietnamese users; the rules above are design choices drawn from them.

## Effect on the 150 crawled products

Before: Mua ngay 146, Không nên mua 1, Chưa đủ dữ liệu 3 ("Mua ngay" was the default branch; 63 products mixed in reviews
of accessory or variant listings). After: Mua ngay 27, Cần kiểm thêm 120, Chưa đủ dữ liệu 3, Không nên mua 0. Main
reasons for "Cần kiểm thêm": the cheapest official price is seen only on websosanh (74), fewer than 3 content reviews
of the matched listings, and review samples that disagree with the platform. Shopee/Lazada data with confirmed prices
and reviews lowers this; lowering the gates does not.

## Real retest of 01/12 and what changed

**Run:** 9 questions through web 3201 -> engine 8201 -> Khuy's new price service (machine 84, live prices on). An audit
compared each answer with the raw service data and the rules above. The fixes are covered by
`engine/tests/test_retest_0112.py`. All rules below were picked by Claude on 01/12 and have not been reviewed by the team.

- **Match.** These are no longer counted as the product:
  - display and demo units ("[HTB]", "demo" in the title or the link);
  - "Likenew", "Kích t12" and "2nd" units ("2nd Gen" still counts);
  - Canadian iPhones (VC/A). ZP/A stays: official Vietnamese AirPods carry it;
  - ear pads, tips, silicone covers, straps and camera-lens glass sold under the product's model code;
  - "Play" and "Active" right after the model number: "Redmi Buds 6 Play" is not "Redmi Buds 6".

  "5G" in a title is the network, not a size. On the 150 products, three cards changed: Redmi Buds 6, Smart Band 9 and
  Switch OLED had mixed in these editions or used units. The verdicts are now Mua ngay 27, Cần kiểm thêm 120 and Chưa đủ
  dữ liệu 3. The labeled pairs went from 0.832 to 0.839, still with 3 false "same". That is a fit number: the rules were
  tuned on those pairs.
- **Same-shop rule.** When a Shopee shop lists the product abnormally cheap, its other listings of that product are set
  aside too. The shop is identified by the shop id in the link; official stores are exempt. Real case: a washer at
  4.980.000đ was excluded, but its 6.497.857đ copy from the same shop had become the best price.
- **Price wording.**
  - "Lowest confirmed price" now always names its seller group ("trong nhóm nơi bán chính hãng").
  - A cheaper confirmed price at a less trusted seller is shown as such, but never chosen.
  - An unverified seller is never called "nơi đáng tin".
  - A price read from a Shopee search card says so, instead of "read on the seller's page".
- **Sources.** A paused, blocked or captcha'd site is reported with its status ("Lazada đang tạm dừng, chưa so được giá
  ở đó"), never as "no listing". A page read without a price is counted as unpriced. One function
  (`evidence.source_gap_vi`) feeds the caveats, the not-found reply and the facts Claude phrases from.
- **User's link.** A link that the link check flags (yellow) is never suggested as one to open. The card says not to buy
  or enter information through it. A Shopee or Lazada link is matched to its listing by item id. When the link's own
  words name nothing known, the product title the service read on the page is tried instead.
- **Product step.** When the user gave no model number and the bot took the one matching product in its data ("nồi
  chiên philips" -> HD9252), the step is `warn` and says so. It is display only: whether a guessed model may still reach
  "Mua ngay" is open for Khuy.
- **Alternatives.** Alternatives are labeled with the listing's own name, not the dataset query. A price seen only on
  websosanh says so. When none passed the wallet check, the text says they are cheaper but still do not fit, and
  @muasam's prompt no longer carries the free-cash figure.

## Retailer pages, reviews and warranty (01/12, Khuy's requests)

**What Khuy chose (01/12):**
- read prices on the retailers' own pages, all 7 groups: TGDĐ/ĐMX, FPT Shop, Viettel Store, CellphoneS, Hoàng Hà,
  Phong Vũ, MediaMart. The contest app is taken as non-commercial for the four whose terms ban commercial use
  (feasibility note of 29/11);
- filter junk reviews, surface complaints about fake goods and warranty, and say where the reviews come from;
- warranty is shown only, never a gate.

**Retailer pages** (`engine/src/momo_agent/retail/`, ported from the momo-techday-2026 prototype with its tests).
- **Finding the page (offline, once).** `dataset/build_retail_map.py` reads each site's product sitemap, as named in
  its robots.txt, and keeps the links whose words match the product. It opens the best link and keeps it only when the
  page's own product is this exact variant with a price. The result is `dataset/retail_pages.jsonl`. websosanh's
  merchant links are not used: its robots.txt disallows `/*direct.htm`.
- **In a chat.** The mapped pages are read again, in parallel with Shopee and Lazada, and cached 6 hours. A page read
  replaces websosanh's row for the same seller. ĐMX and TGDĐ count as one seller: one company, one price list.
- **Gates.**
  - A price counts only when the offer names the asked variant with its size, the price is written on the page, and
    the item is in stock.
  - Otherwise the trail says why there is no price: a page that does not price this variant separately (FPT Shop's
    iPhone 16 page), out of stock, or blocked.
  - A page that cannot be read now falls back to the price the map read, with its time.
- **Politeness.** robots.txt is read first. Requests to one site are at least 2 s apart, or the site's Crawl-delay
  when it is longer. The bot stops on 403, 429 or a challenge. It sends no cookies and an honest User-Agent.
- **First real reads (01/12).** iPhone 16 128GB: Viettel Store 21.990.000đ, MediaMart 22.990.000đ, Hoàng Hà
  24.090.000đ. websosanh had shown MediaMart at 18.990.000đ, and that price was the card's "best price" in the real
  retest.
- **The map (01/12).** 110 confirmed page prices for 37 of the 150 products. The first run without
  `shop.page_is_product` accepted 131 wrong pages, for example a Philips hair dryer for "bàn ủi hơi nước philips" and a
  JBL Go 5 for "jbl charge 5". A product without a model number gets no retailer price. With the map prices, the 150
  products give Mua ngay 30, Cần kiểm thêm 117, Chưa đủ dữ liệu 3; 26 cards change their chosen price.

**Reviews.**
- Ads posted as reviews count for nothing: Vietlott jackpot, "sỉ lẻ", "mình bán", hashtag runs, links. All 8 hits in
  `reviews.jsonl` are ads.
- Reviews of 3★ or less at the chosen seller that say fake, used, opened seal or no warranty card are quoted in the
  seller step. They are read on the accented text, because folded, "hàng giả" equals "hàng giao". On the 150 products
  3 sellers are flagged, all 3 relevant.
- The reviews step says which sites the reviews were read on: Tiki, Shopee, Lazada only.

**Warranty.** The warranty comes from the retailer page's own sentence ("Bảo hành chính hãng 12 tháng"; paid
extended-warranty packages are skipped), or from the seller's listing title, labeled as the seller's claim. When it is
unknown, "Hỏi rõ bảo hành" is added to what the user can check.

**Who set what.** Picked by Claude on 01/12, not yet reviewed:
- the variant and stock gates;
- the 12 s wait for retailer pages;
- the ad and complaint patterns;
- the 700-request cap of the one-off map run.

## Khuy's rule decisions (01/12, after the real tests)

- A review of 3★ or less at the chosen seller that says the goods were fake, used or came without a warranty card
  blocks "Mua ngay": the card says "Cần kiểm thêm" and quotes the review. On the 150 products, 2 cards leave
  "Mua ngay".
- A model the bot picked itself never reaches "Mua ngay". This is the case when the user typed no model number and the
  bot took the one matching product of its data ("nồi chiên philips" -> HD9252). The card names the guess.
- A Shopee search-card price stays a confirmed price; the card says it was read on the search page.
- The free-cash figure stays in @muasam's counter-offer, because the room is the user and the two bots.
- A vague request is asked for a product type, brand, model number or link, never a price range, because the bot
  does not search by price. This applies to the default question and to the one Claude writes.
- Also from 01/12, not a decision: @taichinh's Claude text gets the same code check as @muasam's. Every money amount
  must be in the facts, and there is no "không ảnh hưởng" promise when a wallet check failed.

## Trusted retailers for products outside the list (01/12, 14:00-14:40)

**Why:** Khuy asked "iphone 12 mini" three ways and got "Chưa đủ dữ liệu" every time. Shopee and Lazada gave 104
listings, all cases and spare parts, and no other seller was looked at. Khuy: searching only Shopee and Lazada is not
enough, the bot must also look at the trusted retail sites.

**What changed (`engine/src/momo_agent/retail/catalog.py`):**
- `dataset/build_retail_catalog.py` saves every product link of each switched-on site's product sitemap to
  `dataset/retail_catalog/<site>.txt.gz`. The run of 01/12 14:00 read 121.647 links from 6 sites in 191 requests.
  ĐMX (and so TGDĐ) is not in it yet, see "Still open" below.
- For a product outside the 150 items, the chat finds the matching links in those lists with no request (same rules as
  `build_retail_map.py`). It then opens at most 2 pages per site, in parallel with Shopee and Lazada, through the same
  PoliteFetcher and the same page gates (exact variant, price written on the page, in stock).
- Links whose folder or first words name a repair, a spare part or a case are never opened, unless the user typed that
  word. On 01/12, "/thay/man-hinh-...-iphone-12-mini" and "/op-lung/galaxy-s24-fe-mint" were the first links found.
- The card's source step and the not-found reply name every chain and what its page said ("CellphoneS: hết hàng",
  "MediaMart: trang không còn", "FPT Shop: không có trang bán mẫu này"). When nothing matches, the reason names them
  too, so Claude's text says it.

**Real run on machine 84 (01/12 14:09-14:40):**
- "iphone 12 mini": still "Chưa đủ dữ liệu", now with evidence: CellphoneS out of stock, MediaMart page gone, Hoàng Hà
  page without a product, no page at FPT Shop, Viettel Store, Phong Vũ.
- "samsung galaxy s24 fe" (not in the list): FPT Shop page 12.490.000đ; "Cần kiểm thêm" because the listings name two
  configurations.
- "iphone 16e 128gb" (not in the list, pages on all 6 chains): no page price. Hoàng Hà's page names the product but
  lists no price of its own (opened and checked); CellphoneS out of stock. Shopee again gave only cases and other phones.
- Page-price hit rate for off-list products: 2 products with pages tried, too few to call it high or low. For the 150
  products the map found a page price for 37.
- "tai nghe airpods 4" unchanged ("Mua ngay", Hoàng Hà 2.990.000đ). 387 tests; chat scorer without a key 0,814.
- Fixed after the run (3001d4a): a name without a model number ("máy giặt lg 9kg" matched 10 washer pages) reads no
  retailer page, since the bot asks which model; a reopened session (`api._get_session`) keeps the retailer rows of an
  off-list product. Tested only with stubs, not run for real: the branch with live prices off, and a pasted
  Shopee/Lazada link of an off-list product.

**Picked by Claude, not reviewed:** 2 pages per site per chat; the repair/part/case word list.

**Still open:**
- ĐMX link list: its sitemap is about 391 files, and the map run of 01/12 already read those files plus up to 150 ĐMX
  pages. It is left for a later day (feasibility note: at most 500 requests per site per day). Command, from `engine/`:
  `ENABLE_RETAIL_PAGES=1 uv run python ../dataset/build_retail_catalog.py dienmayxanh`.
- Refreshing the lists: rerun the same command without a site name (about 3 minutes for the 6 sites). A link only says a
  page existed then; prices are always read at chat time.
- Used units: the bot keeps them apart from new ones (rule "tình trạng mới/cũ"). Whether to show "chỉ còn máy cũ" for a
  product no chain sells new is Khuy's call.
