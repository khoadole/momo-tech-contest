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
