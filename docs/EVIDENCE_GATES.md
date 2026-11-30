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
| Reviews | >= 3 content reviews of the matched listings, adjusted rating >= 4.0 | `warn` (too few, or 3.5-4.0) or `fail` (< 3.5 on enough reviews: "Không nên mua") |

Thresholds live in `constants.py`. REVIEW_GOOD_AVG (4.0) was picked by Claude on 01/12 and is not reviewed; the others
were already in the code. `GET /api/about` publishes every rule with its threshold and who set it.

Claude never sees a rating or review quotes when the review gate has too few reviews, and `room._advisor_text_ok` checks
its wording (no stronger verdict than the code's, no quality claim without enough reviews, no "đảm bảo chính hãng",
every money amount copied from the facts); a failed check falls back to the rule-written text.

## Why (research of 01/12, read levels in brackets)

- No major shopping assistant shows a full step-by-step evidence trail; the closest is Amazon generating a "Customers say"
  highlight only when "multiple customers share the same opinion" [page read,
  https://www.aboutamazon.com/news/amazon-ai/amazon-ai-generated-review-highlights]. ChatGPT shopping research says
  initial prices "may not be the lowest available" [help page read, https://help.openai.com/en/articles/12911370-using-shopping-research].
- A verdict gated on evidence has a precedent in FEVER's "NotEnoughInfo" label; scoring label plus correct evidence gives
  31.87% vs 50.91% for the label alone [abstract, https://arxiv.org/abs/1803.05355].
- Letting the AI abstain kept clinicians' accuracy at 64% (56% with wrong AI) but increased missed diagnoses by 18% when
  they were told it abstained [abstract, preprint, 259 clinicians, https://arxiv.org/abs/2508.07617]. Hence "Cần kiểm
  thêm" always names what is missing and what to check; it never reads as reassurance.
- Explanations "increased the chance that humans will accept the AI's recommendation, regardless of its correctness"
  [abstract, CHI'21, https://arxiv.org/abs/2006.14779]. Hence the trail is collapsed by default.
- First-person hedges ("I'm not sure, but...") reduced over-reliance [abstract, FAccT'24, 404 people, medical questions,
  exploratory analysis, https://arxiv.org/abs/2405.00623]. Hence "Mình chưa chắc, vì ...".
- None of the sources studied shopping or Vietnamese users; the rules above are design choices drawn from them.

## Effect on the 150 crawled products

Before: Mua ngay 146, Không nên mua 1, Chưa đủ dữ liệu 3 ("Mua ngay" was the default branch; 63 products mixed in reviews
of accessory or variant listings). After: Mua ngay 27, Cần kiểm thêm 118, Không nên mua 2, Chưa đủ dữ liệu 3. Main
reasons for "Cần kiểm thêm": the cheapest official price is seen only on websosanh (74), and fewer than 3 content reviews
of the matched listings. Shopee/Lazada data with confirmed prices and reviews lowers this; lowering the gates does not.
