# Codeable resources for a 3-day Vietnamese AI-fintech build (datasets, open APIs, models) — tested 2026-11-28

Method note: all API checks were live `curl` GET requests from one host on 2026-11-28 (low volume, no captcha solving). "000" = no response within 20 s from this host (unreachable from here, not necessarily down). Dataset metadata was pulled from the HuggingFace Hub API / datasets-server and GitHub API (`gh`); only metadata, cards and first rows were read, except the ChongLuaDao `urls.txt` (568 KB), which was downloaded to the scratchpad for counting.

## 1. Datasets: Vietnamese scam/spam SMS, receipts/invoices, finance QA, phishing URLs, speech — licence, size, last update

### Takeaway
The only credible, commercially-usable (CC BY 4.0) **real** Vietnamese SMS scam corpus found on Hugging Face is one dataset (2,991 messages, PII-masked, updated Aug 2026); everything else for scam text is either e-commerce review spam (wrong domain, NC), empty, or synthetic-to-be-made. Receipt OCR (MC-OCR 2021) has **no stated licence** (no declarable legal basis without permission) and the best speech corpus (VIVOS) is **CC BY-NC-SA**; prefer FPT Open Speech (permissive) and Common Voice (CC0, low-confidence details) where possible. No public Vietnamese bank-transfer-memo or consumer-complaint dataset was found — those must be simulated.

### Cited Findings

**Scam / spam / phishing text**
- `trannguyenthaituan/vietnamese_sms_dataset` — "Quality-Assured Vietnamese SMS Phishing Dataset (Official Release)"; licence **CC BY 4.0**; binary label (`0` = legitimate, `1` = spam/scam); files `full_dataset.csv` = **2,991** messages, `train.csv` = 2,394, `test.csv` = 597 (leakage-controlled split). (The datasets-server row count of 5,982 is the sum of the three overlapping splits, not unique messages.) Last modified 2026-08-07. Columns `message_id, date, message, label`. — [HF card](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset)
  - Claims: real SMS, "not AI-generated or translated", contributors gave consent; PII replaced by tokens `[PHONE] [BANK_ACC] [MONEY] [NUMBER] [TIME] [DATE]`; IRB exemption code `IRB-2026-NLP-0428`; Chống Lừa Đảo team granted permission to use their 50,000-URL list as a labelling criterion. — [HF card](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset)
  - Reported 5-fold CV baselines (after Jaccard ≥ 0.85 dedup): PhoBERT-base F1 96.63%; **char 3–5-gram SVM F1 93.40%**; Linear SVM 92.30%; Logistic Regression 88.28%; Multinomial NB 78.32%. — [HF card](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset)
  - Citation listed as an IEEE Access 2026 article (I did not verify publication). — [HF card](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset)
  - Sample rows observed: legit VCB OTP message, Viettel "CMND hết hiệu lực" notice (label 0). — [datasets-server first rows](https://datasets-server.huggingface.co/first-rows?dataset=trannguyenthaituan/vietnamese_sms_dataset&config=default&split=train)
- `trannguyenthaituan/vietnamese_sms_phishing_sample` — 300-message evaluation sample (`message_id, text`, no label column in the file), CC BY 4.0, modified 2026-07-29. Example rows: fake Vietcombank login alert pointing to `vietcombank.vn-gll.top`, fake ACB foreign-spend alert to `acb.i-pay.vip`. — [HF card](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_phishing_sample)
- `kienlovc/vietnamese_sms_dataset` — byte-identical copy of the above card and data (same 12,794-byte README, same sizes), modified 2026-11-24. Cite the original, not the mirror. — [HF](https://huggingface.co/datasets/kienlovc/vietnamese_sms_dataset)
- `hoang2501/Vietnamese_Scam_Conversation` — tagged Apache-2.0 but **the repo contains no data files** (datasets-server: "EmptyDatasetError"). — [HF](https://huggingface.co/datasets/hoang2501/Vietnamese_Scam_Conversation)
- ViSpam family = **e-commerce review spam, not SMS/chat scam**: labels NO-SPAM / SPAM-1 (fake review) / SPAM-2 (brand-only) / SPAM-3 (irrelevant). `SEACrowd/vispamreviews` licence **CC BY-NC 4.0** (2024-06-24); `sonlam1102/vispamdetection` and `vispamdetection2` tagged MIT on HF but **gated** (auth required), modified 2026-01-28; the matching GitHub repo `sonlam1102/vispamdetection` has **no licence** — conflicting signals. — [SEACrowd card](https://huggingface.co/datasets/SEACrowd/vispamreviews); [HF gated repo](https://huggingface.co/datasets/sonlam1102/vispamdetection); [GitHub](https://github.com/sonlam1102/vispamdetection)
- Academic background: Pham & Le-Hong, "Content-based Approach for Vietnamese Spam SMS Filtering" (2017) — dataset public availability not confirmed. — [arXiv 1705.04003](https://ar5iv.labs.arxiv.org/html/1705.04003)

**Phishing URL lists (.vn)**
- `elliotwutingfeng/ChongLuaDao-Phishing-Blocklist` — repo description literally says "**(Defunct)**"; README: "URLs and IP Addresses in this blocklist are compiled by the Chống Lừa Đảo project" and "not sponsored, endorsed, or otherwise affiliated with the Chống Lừa Đảo project". Repo licence BSD-3-Clause (covers the scraper code/repo). `urls.txt` last changed **2024-05-16** (later commits are dependency bumps, last 2026-10-30). — [GitHub repo](https://github.com/elliotwutingfeng/ChongLuaDao-Phishing-Blocklist); [commit history of urls.txt](https://github.com/elliotwutingfeng/ChongLuaDao-Phishing-Blocklist/commits/main/urls.txt)
  - My count on the downloaded `urls.txt`: **34,468 entries; 908 hosts ending in `.vn`; 541 hosts with substring "momo"; 432 with substring "vcb"/"vietcombank"** (substring matches, may include false positives) (e.g. `406.momo-live.vip`, `1wlvcb.top`). — [urls.txt](https://raw.githubusercontent.com/elliotwutingfeng/ChongLuaDao-Phishing-Blocklist/main/urls.txt)
  - **Data licence: unknown.** BSD-3 is the mirror author's licence; the data originates from chongluadao.vn, and the SMS dataset authors above explicitly sought Chống Lừa Đảo's permission to use their URL list. — [mirror README](https://github.com/elliotwutingfeng/ChongLuaDao-Phishing-Blocklist); [SMS card](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset)
- Related: `7zones/chongluadao-extension` (browser extension, no licence, 66★, pushed 2025-04-26); `aidenpearce001/Phishing-detection-ML` (MIT, phishing-website ML "for Project Chongluadao", last push 2021-08-10). — [GitHub](https://github.com/7zones/chongluadao-extension); [GitHub](https://github.com/aidenpearce001/Phishing-detection-ML)

**Receipt / invoice OCR**
- MC-OCR 2021 (RIVF 2021 "Mobile Captured Receipt Recognition" challenge): 2,436 images of Vietnamese receipts captured on mobile; distribution was via `rivf2021-mc-ocr.vietnlp.com` (dataset tab). Licence terms **not found**; the site was unreachable from this host (curl 000) on 2026-11-28. — [MCOCR preprint](https://people.cs.umu.se/sonvx/files/MCOCR_Preprint.pdf); [CodaLab competition](https://competitions.codalab.org/competitions/27798)
- HF mirror `tqhuyen/MC_OCR2021` — licence tag **`unknown`**, modified 2022-12-02; fields `img_id, anno_polygons, anno_texts, anno_labels` with key-info labels **SELLER / ADDRESS / TIMESTAMP / TOTAL_COST** (e.g. "MINIMART ANAN … Tổng tiền: 74,000"). — [HF](https://huggingface.co/datasets/tqhuyen/MC_OCR2021)
- `wuiynosuy/Bill_dataset_vietnamese` — `image, text` pairs; the first rows are the same MINIMART ANAN / VinCommerce receipts as MC-OCR, i.e. MC-OCR-derived; **no licence tag** → treat as unknown (inherits MC-OCR). — [HF](https://huggingface.co/datasets/wuiynosuy/Bill_dataset_vietnamese)
- `N9h1ax/Vietnamese_invoices` — Apache-2.0, **1,159 rows, ~101 MB**, modified 2026-04-22, Donut-style `ground_truth` JSON (`sohoadon, ngaynhapkho, nhacungcap, kho …`). Caveat: the first three rows have identical ground truth ("VB 1203", "Ngày 5 tháng 5 năm 2022", "Công ty vật liệu Điện tử SH") and are **warehouse receipt slips (phiếu nhập kho), not retail VAT e-invoices** — looks templated/augmented. — [HF](https://huggingface.co/datasets/N9h1ax/Vietnamese_invoices)
- MC-OCR solution repos `ndcuong91/MC_OCR` (99★) and `manhph2211/MC-OCR` (35★) have **no licence**. — [GitHub](https://github.com/ndcuong91/MC_OCR); [GitHub](https://github.com/manhph2211/MC-OCR)

**Finance / banking / legal QA**
- `iaiuet/banking_sentiment_vietnamese` — 12,000 news paragraphs (10k train / 2k test) about Vietnamese banks with topic (`chu_de`), bank name, date, positive/negative/neutral; **no licence tag** (unknown); modified 2025-09-20. — [HF](https://huggingface.co/datasets/iaiuet/banking_sentiment_vietnamese)
- `HoangVuSnape/Vietnamese_Banking_QA` — 814 simple Q/A (e.g. "Tên giao dịch của VietinBank là gì?"), no licence tag. — [HF](https://huggingface.co/datasets/HoangVuSnape/Vietnamese_Banking_QA)
- `ura-hcmut/Vietnamese-Customer-Support-QA` — CC BY-NC 4.0, 1K–10K rows, modified 2026-10-15 (rows not readable anonymously). — [HF](https://huggingface.co/datasets/ura-hcmut/Vietnamese-Customer-Support-QA)
- `Zenng2812/vietnamese-financial-summary` — CC BY-NC 4.0, 1K–10K; `duong2110/finance-sentiment-vietnamese` — no licence. — [HF search](https://huggingface.co/datasets?search=vietnamese%20financial)
- `th1nhng0/vietnamese-legal-documents` — CC BY 4.0, ~518K documents with metadata, full-text HTML and cross-document relations (amends/cites/repeals), **sourced from vbpl.vn** (Ministry of Justice legal portal); full text ~3.5 GB download (do not pull whole). — [HF card](https://huggingface.co/datasets/th1nhng0/vietnamese-legal-documents)
- `GreenNode/zalo-ai-legal-text-retrieval-vn` — MIT, 10K–100K, legal retrieval pairs (Zalo AI 2021). — [HF](https://huggingface.co/datasets/GreenNode/zalo-ai-legal-text-retrieval-vn)

**Speech**
- VIVOS (`AILAB-VNUHCM/vivos`) — **CC BY-NC-SA 4.0**; 11,660 train + 760 test utterances (~1.7 GB). — [HF](https://huggingface.co/datasets/AILAB-VNUHCM/vivos); [Zenodo](https://zenodo.org/records/7068130)
- FPT Open Speech Dataset (FOSD) — ~30 h Vietnamese, released 2018 by FPT under the "FPT Public License" (MIT-style: use, modify, redistribute, sell, keep notice). Only Mendeley mirrors found, not FPT's original page. HF mirror `ademax/fpt-vie-speech2text`: 25,921 clips (~820 MB), no licence tag. — [Mendeley Data](https://data.mendeley.com/datasets/k9sxg2twv4/4); [HF mirror](https://huggingface.co/datasets/ademax/fpt-vie-speech2text)
- Common Voice Vietnamese (**low confidence**: from a search digest of a `dev.` Data Collective instance; the terms came from an entry titled "newest test") — "Common Voice Scripted Speech 24.0 – Vietnamese", **CC0-1.0**, MP3, ~427 MB, listed on Mozilla Data Collective; Common Voice moved off HF to Mozilla Data Collective from Oct 2025; Data Collective terms forbid re-hosting and speaker re-identification. An older version (v14) had < 5 h validated Vietnamese audio. — [Mozilla Data Collective listing](https://dev.datacollective.mozillafoundation.org/datasets); [HF note](https://huggingface.co/datasets/pkpk15/common_voice_17_0); [arXiv 2603.14779](https://arxiv.org/html/2603.14779v1)

**Reference data (non-ML)**
- Admin units: `thanglequoc/vietnamese-provinces-database` (MIT, 1,874★, pushed 2026-10-14, SQL+GIS); `daohoangson/dvhcvn` (**GPL-3.0**, pushed 2026-11-28). — [GitHub](https://github.com/thanglequoc/vietnamese-provinces-database); [GitHub](https://github.com/daohoangson/dvhcvn)

### Inferences
- For scam detection, only the CC BY 4.0 SMS corpus has a declarable legal basis. The ChongLuaDao URL list has no stated data licence → needs permission from Chống Lừa Đảo (as the SMS authors obtained) or exclusion; a fallback is a team-curated list of official bank/wallet domains + heuristic rules. Never re-publish the list.
- The blocklist shows heavy brand impersonation of payment brands (hundreds of hosts with "momo"/"vcb" substrings) — useful motivation slide, pending licence.
- The dataset's own baseline shows a **char-n-gram SVM reaching F1 ≈ 93%** — a deterministic, explainable, CPU-only classifier that is credible "non-wrapper" evidence; the LLM can sit on top only for explanation.
- Because the SMS corpus is binary and small, scam-*type* taxonomy (fake bank alert, fake CSKH, job scam, loan scam, "đóng phí nhận quà") must be annotated by the team on top — that annotation is itself value-add.
- MC-OCR (+ derivative `Bill_dataset_vietnamese`), `banking_sentiment_vietnamese`, `Vietnamese_Banking_QA`, `keepitreal/vietnamese-sbert`: **no stated licence → no declarable legal basis; needs permission or exclusion.** NC-licensed items (VIVOS, Vintern, SEACrowd ViSpam, ura-hcmut QA) are declarable, but whether a sponsored contest counts as non-commercial is an open question.

### Gaps
- Class balance of the SMS corpus (datasets-server stats failed on the `label` column).
- Kaggle: no Vietnamese SMS-scam dataset surfaced in search; not checked directly on kaggle.com.
- **No public Vietnamese bank-transfer-memo (nội dung chuyển khoản) or consumer-complaint dataset found** on HF (searches "vietnamese transaction", "vietnamese complaint", "vietnamese fraud", "vietnamese tax" returned nothing).
- MC-OCR official terms of use (site unreachable); FOSD licence only confirmed via mirrors.
- Common Voice vi: hours, licence and terms on the production Mozilla Data Collective page not verified.
- Whether the MoMo Tech Contest counts as "non-commercial" for CC BY-NC resources.
- Whether the SMS dataset's IEEE Access paper is actually published.

## 2. Open APIs — live curl results (GET, 2026-11-28)

### Takeaway
Reliable no-key endpoints exist for **bank list/BIN (VietQR), admin units (post-2025 34-province map), Vietcombank FX, a PNJ gold price feed, and company tax-code lookup (VietQR business API)**. GDT e-invoice lookup is captcha-protected; masothue and SJC are behind Cloudflare; GHN/GHTK require tokens; Petrolimex and EVN tariffs are not machine-readable (embed static tables). VietQR payloads can be generated **locally** per the NAPAS/EMVCo spec — verified byte-for-byte against a published reference.

### Cited Findings
| Endpoint | HTTP | Observed fields / notes |
|---|---|---|
| [api.vietqr.io/v2/banks](https://api.vietqr.io/v2/banks) | **200** JSON | "Total 76 banks"; fields `id, name, code, bin, shortName, short_name, logo, transferSupported, lookupSupported, support, isTransfer, swift_code`. Includes e-wallet BINs: **MoMo 971025**, ViettelMoney 971005, VNPTMoney 971011, CAKE 546034, Timo 963388. VCB = 970436, VietinBank = 970415. |
| [api.vietqr.io/v2/business/0316794479](https://api.vietqr.io/v2/business/0316794479) | **200** JSON, no key | `id, name, internationalName, shortName, address, status` ("NNT đang hoạt động"); metadata says aggregated from GDT site "vài giây trước", `source: gdt.gov.vn`. → usable **tax-code (MST) lookup**. |
| [img.vietqr.io/image/970436-1234567890-compact2.png?amount=50000&addInfo=…](https://img.vietqr.io/image/970436-1234567890-compact2.png?amount=50000&addInfo=test) | **301 → 200** `image/svg+xml` | Quick-link QR image renders without key (redirects .png→.svg). |
| [provinces.open-api.vn/api/v2/p/](https://provinces.open-api.vn/api/v2/p/) | **200** JSON | **34 provinces** (current 2-tier map: province → ward); fields `name, code, division_type, codename, phone_code, wards`. [`/api/v2/p/79?depth=2`](https://provinces.open-api.vn/api/v2/p/79?depth=2) → TP.HCM with **168 wards** (`name, code, division_type, codename, province_code`). |
| [provinces.open-api.vn/api/p/](https://provinces.open-api.vn/api/p/) | **302 → /api/v1/p/** | v1 = old map, **63 provinces** (counted), 3-tier (`districts`). Use v2 for current addresses. |
| [portal.vietcombank.com.vn/…/pXML.aspx](https://portal.vietcombank.com.vn/Usercontrols/TVPortal.TyGia/pXML.aspx) | **200** XML | `<Exrate CurrencyCode CurrencyName Buy Transfer Sell>`; header comment: **"For reference only. Only one request every 5 minutes!"** (cache server-side). |
| [vietcombank.com.vn/api/exchangerates?date=2026-11-27](https://www.vietcombank.com.vn/api/exchangerates?date=2026-11-27) | **200** JSON | `Count=20, Date, UpdatedDate, Data[currencyName, currencyCode, cash, transfer, sell, icon]` — USD cash 25,620 / transfer 25,650 / sell 26,030; supports historical `date`. |
| [edge-api.pnj.io/ecom-frontend/v1/get-gold-price?zone=00](https://edge-api.pnj.io/ecom-frontend/v1/get-gold-price?zone=00) | **200** JSON | `data[masp, tensp, giaban, giamua]` e.g. SJC 999.9 giaban 13600 / giamua 13100 (unit undocumented; undocumented/unofficial frontend API). |
| [sjc.com.vn/xml/tygiavang.xml](https://sjc.com.vn/xml/tygiavang.xml) | **403** | Cloudflare "Just a moment…" challenge — do not bypass. |
| [api.btmc.vn](http://api.btmc.vn/api/BTMCAPI/getpricebtmc), [giavang.doji.vn](http://giavang.doji.vn/api/giavang/) | 000 / **503** | BTMC unreachable from this host; DOJI 503. |
| [petrolimex.com.vn](https://www.petrolimex.com.vn/) | **200** HTML | Product names present (Xăng E10 RON 95-V, E5 RON 92-II, DO 0,001S-V…) but **no prices in static HTML** (JS-loaded). → hard-code a dated price table. |
| [evn.com.vn … Bieu-gia-ban-le-dien](https://www.evn.com.vn/c3/evn-va-khach-hang/Bieu-gia-ban-le-dien-9-79.aspx) | **200** HTML | No tier table in static text. Use the published decision (below). |
| [hoadondientu.gdt.gov.vn](https://hoadondientu.gdt.gov.vn/) | **200** (Next.js) | [`/api/captcha`](https://hoadondientu.gdt.gov.vn/api/captcha) → 200 JSON `{key, content:<svg…>}` → **invoice lookup is captcha-gated**; `:30000/captcha` unreachable. Not automatable without bypass → out of scope. |
| [tracuunnt.gdt.gov.vn/tcnnt/mstdn.jsp](http://tracuunnt.gdt.gov.vn/tcnnt/mstdn.jsp) | **302** (http→https), https 000 | Not followed further; captcha there not observed by me. |
| [masothue.com](https://masothue.com/) | **403** | Cloudflare "Attention Required". Use VietQR business API instead. |
| [GHN master-data/province](https://online-gateway.ghn.vn/shiip/public-api/master-data/province) | **401** | "Authorization header is required!" (needs merchant token). |
| [GHTK shipment/fee](https://services.giaohangtietkiem.vn/services/shipment/fee) | **401** | "Cần cung cấp token hợp lệ" (error_code 20101). |
| [vnpost.vn](https://www.vnpost.vn/) | **302** → vietnampost.vn | Only the homepage redirect was observed; tracking API not investigated. |
| [lookup.binlist.net/970436](https://lookup.binlist.net/970436) | **200** | `{"number":null,"country":{},"bank":{}}` — domestic NAPAS BINs are **not** in binlist; use VietQR bank list as the BIN table. |

- **EVN residential tariff (static table to embed):** from 1/11/2026, 5 tiers (was 6), per Decision **2892/QĐ-BCT** (31/10/2026), prices **excl. VAT**: Tier 1 (0–100 kWh) **1,901**; Tier 2 (101–200) **2,289**; Tier 3 (201–400) **2,894**; Tier 4 (401–700) **3,456**; Tier 5 (701+) **3,844** đ/kWh; average retail price 2,159.9037 đ/kWh. Tiers 1 & 5 + decision number + "excl. VAT" corroborated by SGGP; tiers 2–4 confirmed by grep of the raw Báo Pháp Luật HTML. (The 1,582/1,795/2,236/2,754/3,142 figures on the same page are the **wholesale price to rural retail units**, not household prices.) Peak-hour framework was also changed in April 2026 (evening = peak). — [Báo Pháp Luật](https://baophapluat.vn/tu-1-11-gia-dien-sinh-hoat-con-5-bac-cao-nhat-3-844-dong-kwh.html); [SGGP](https://www.sggp.org.vn/chi-tiet-gia-ban-le-dien-ap-dung-tu-ngay-1-11-2026-post880092.html); [Tuổi Trẻ](https://tuoitre.vn/bo-cong-thuong-chinh-thuc-thay-doi-khung-gio-tinh-gia-dien-buoi-toi-la-gio-cao-diem-2026042410430101.htm)

- **Local VietQR (NAPAS 247 / EMVCo) generation — verified.** Reference static payload for ACB (BIN 970416) acct 257678859 from the MIT library `xuannghia/vietnam-qr-pay` README: `00020101021138530010A0000007270123000697041601092576788590208QRIBFTTA53037045802VN6304AE9F`. My 20-line stdlib Python below reproduces it **exactly (CRC AE9F)**. Dynamic payload (with amount tag 54 and memo tag 62/08) produced `…5405500005802VN62190815TT HOA DON DIEN63049FBC` — structure follows the same spec but **has no external reference, so only the static case is verified**. Note `len()` counts characters while CRC runs over bytes → keep memo ASCII (VietQR memos are normally unaccented anyway). — [vietnam-qr-pay README](https://github.com/xuannghia/vietnam-qr-pay)

```python
def tlv(i, v): return f"{i}{len(v):02d}{v}"
def crc16(s):  # CRC-16/CCITT-FALSE, as required by EMVCo tag 63
    c = 0xFFFF
    for b in s.encode():
        c ^= b << 8
        for _ in range(8): c = ((c << 1) ^ 0x1021) if c & 0x8000 else c << 1
        c &= 0xFFFF
    return f"{c:04X}"
def vietqr(bin_, acc, amount=None, memo=None):
    cons = tlv("38", tlv("00", "A000000727") + tlv("01", tlv("00", bin_) + tlv("01", acc)) + tlv("02", "QRIBFTTA"))
    p = tlv("00", "01") + tlv("01", "12" if amount else "11") + cons + tlv("53", "704")
    if amount: p += tlv("54", str(amount))
    p += tlv("58", "VN")
    if memo: p += tlv("62", tlv("08", memo))
    p += "6304"
    return p + crc16(p)
assert vietqr("970416", "257678859") == "00020101021138530010A0000007270123000697041601092576788590208QRIBFTTA53037045802VN6304AE9F"
```
- Other MIT VietQR libs: `nguyenchanh0201/vietqr-node` (build/parse/decode offline), `Ngochiendev/vietqr-core` (.NET), `ducnpdev/vietqr`; `vietqr/vietqr-node` is licence "other". `vietnam-qr-pay` also decodes MoMo/ZaloPay multi-purpose QR and VNPayQR. — [GitHub search results](https://github.com/xuannghia/vietnam-qr-pay); [vietqr-node](https://github.com/nguyenchanh0201/vietqr-node)

### Inferences
- A **QR decoder/validator** (parse TLV, recompute CRC, look up BIN → bank name, flag mismatched beneficiary/ amount/ memo) is a fully deterministic anti-scam or payment-assistant component built from the VietQR bank list + spec — no LLM needed.
- Tax-code lookup via VietQR business API (GDT-sourced, no key) enables merchant/household-business verification ("is this MST active, does the name match the invoice?"). Being a third-party aggregator, cache results and declare it.
- For FX/gold/fuel/electricity, the honest design is "live where a stable public feed exists (VCB, PNJ), dated static tables otherwise (EVN 2892/QĐ-BCT, Petrolimex)", with timestamps shown to judges.
- Because judges self-test until 11/12, any live dependency (PNJ, VCB 5-min limit, provinces API) needs a server-side cache + fallback snapshot.

### Gaps
- Official VietQR/NAPAS spec PDF not fetched (verification relied on a library reference vector).
- VietQR `generate` / account-lookup endpoints need client-id/API key (not tested; POST anyway).
- No working no-key fuel-price or SJC feed; PNJ price unit not documented.
- No public VNPost/GHN/GHTK tracking without merchant tokens.

## 3. Vietnamese models (OCR, ASR/TTS, LLMs, embeddings) + Bedrock frontier models

### Takeaway
Permissive, locally-runnable stacks exist for every modality: **VietOCR/PaddleOCR (Apache-2.0)** for OCR, **PhoWhisper (BSD-3) / Whisper-large-v3(-turbo) (Apache/MIT)** for ASR, **Qwen2.5/Qwen3 (Apache-2.0)** and **PhoGPT (BSD-3)** for LLMs, **bge-m3 (MIT) / AITeamVN Vietnamese_Embedding / bkai bi-encoder (Apache-2.0)** for embeddings. The traps are licences: **Vintern-1B (HF: CC BY-NC 4.0), PhoBERT-base-v2 (AGPL-3.0), F5-TTS-Vietnamese (CC BY-NC-SA), MMS-TTS-vie (CC BY-NC), viXTTS (custom Coqui public model licence, terms not read)**. Vietnamese TTS with a permissive licence is the weakest spot. On Bedrock: Claude's docs say it handles "most world languages that use standard Unicode characters" but Vietnamese is not in its benchmark table (Claude vision page not fetched); Nova's docs claim 200+ languages but Vietnamese is not among its 15 optimised ones; Llama 4's model card lists Vietnamese (Bedrock availability of Llama 4 not checked); Amazon Transcribe supports vi-VN, Amazon Polly does not.

### Cited Findings

**OCR / document VLM**
- `pbcquoc/vietocr` — Apache-2.0, 837★, pushed 2026-11-25 (Transformer OCR for Vietnamese text lines). — [GitHub](https://github.com/pbcquoc/vietocr)
- `PaddlePaddle/PaddleOCR` — Apache-2.0, 93k★; Vietnamese is covered by the **Latin** PP-OCRv5 recognizer (`latin_PP-OCRv5_mobile_rec`), reported 84.7% accuracy on a 3,111-image Latin-script set; no dedicated Vietnamese model. `PP-OCRv5_server_rec` on HF is Apache-2.0. — [GitHub](https://github.com/PaddlePaddle/PaddleOCR); [PP-OCRv5 multilingual docs](https://www.paddleocr.ai/main/en/version3.x/algorithm/PP-OCRv5/PP-OCRv5_multi_languages.html); [HF](https://huggingface.co/PaddlePaddle/PP-OCRv5_server_rec)
- `5CD-AI/Vintern-1B-v3_5` — ~0.94B params, HF licence **CC BY-NC 4.0**, modified 2026-11-20 (also v2: CC BY-NC 4.0). Conflict: the `5CD-AI/Vintern` GitHub repo is MIT (it is a fork of InternVL). Treat model weights as **non-commercial**. — [HF](https://huggingface.co/5CD-AI/Vintern-1B-v3_5); [GitHub](https://github.com/5CD-AI/Vintern)
- Permissive VLM alternatives: `Qwen/Qwen2.5-VL-7B-Instruct` (Apache-2.0, 8.3B), `Qwen/Qwen3-VL-8B-Instruct` (Apache-2.0, 8.8B), `erax-ai/EraX-VL-7B-V1.5` (Apache-2.0, 8.3B). — [HF Qwen2.5-VL](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct); [HF Qwen3-VL](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct); [HF EraX](https://huggingface.co/erax-ai/EraX-VL-7B-V1.5)

**ASR**
- `vinai/PhoWhisper-large` / `-small` — **BSD-3-Clause** (repo `VinAIResearch/PhoWhisper` BSD-3). — [HF](https://huggingface.co/vinai/PhoWhisper-large); [GitHub](https://github.com/VinAIResearch/PhoWhisper)
- `openai/whisper-large-v3` Apache-2.0 (1.54B); `whisper-large-v3-turbo` MIT (0.81B). — [HF](https://huggingface.co/openai/whisper-large-v3); [HF](https://huggingface.co/openai/whisper-large-v3-turbo)
- `nguyenvulebinh/wav2vec2-base-vietnamese-250h` — CC BY-NC 4.0. — [HF](https://huggingface.co/nguyenvulebinh/wav2vec2-base-vietnamese-250h)
- Amazon Transcribe: **vi-VN supported, batch + streaming**, number transcription batch only, custom vocabulary yes, custom language models / PII redaction / Call Analytics no. — [AWS Transcribe supported languages](https://docs.aws.amazon.com/transcribe/latest/dg/supported-languages.html)
- FPT.AI STT pricing page says "Please contact for detailed pricing" (hotline 1900 638 399). TTS v5 endpoint limited to 5,000 characters/request; TTS pricing page shows no numbers. — [FPT.AI STT pricing](https://docs.fpt.ai/docs/en/speech/documentation/stt-pricing); [FPT.AI TTS docs](https://docs.fpt.ai/docs/en/speech/documentation/text-to-speech)

**TTS**
- `facebook/mms-tts-vie` CC BY-NC 4.0 (36M params); `hynt/F5-TTS-Vietnamese-ViVoice` CC BY-NC-SA 4.0 (92k downloads, updated 2026-11-27); `capleaf/viXTTS` licence name "coqui-public-model-license" (terms not read). — [HF](https://huggingface.co/facebook/mms-tts-vie); [HF](https://huggingface.co/hynt/F5-TTS-Vietnamese-ViVoice); [HF](https://huggingface.co/capleaf/viXTTS)
- Amazon Polly language list has **no Vietnamese**. — [Polly supported languages](https://docs.aws.amazon.com/polly/latest/dg/supported-languages.html)
- Viettel AI markets a TTS API (login on viettelai.vn) — no public price found. Zalo TTS: only unofficial wrappers (`ZaloTTS` on PyPI, needs `ZALO_API_KEY`), no official pricing found. — [Viettel AI](https://viettelai.vn/en/tin-tuc/api-chuyen-van-ban-thanh-giong-noi); [PyPI ZaloTTS](https://pypi.org/project/ZaloTTS); [GitHub iconclub/zalo-tts](https://github.com/iconclub/zalo-tts)

**LLMs**
- `vinai/PhoGPT-4B-Chat` — BSD-3-Clause (repo BSD-3, last push 2024-11-12). — [HF](https://huggingface.co/vinai/PhoGPT-4B-Chat); [GitHub](https://github.com/VinAIResearch/PhoGPT)
- `Viet-Mistral/Vistral-7B-Chat` — AFL-3.0, **gated (manual approval)**, 7.3B, last modified 2024-02-27 (approval may not arrive within 3 days). — [HF](https://huggingface.co/Viet-Mistral/Vistral-7B-Chat)
- `SeaLLMs/SeaLLMs-v3-7B-Chat` / `-1.5B-Chat` — licence "other / seallms" (custom). — [HF](https://huggingface.co/SeaLLMs/SeaLLMs-v3-7B-Chat)
- `Qwen/Qwen2.5-7B-Instruct`, `Qwen/Qwen3-8B` — Apache-2.0. `arcee-ai/Arcee-VyLinh` (3.4B) Apache-2.0; `vilm/vinallama-7b-chat` Llama-2 licence; `ura-hcmut/ura-llama-7b` gated "other". — [HF Qwen2.5](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct); [HF Qwen3](https://huggingface.co/Qwen/Qwen3-8B); [HF VyLinh](https://huggingface.co/arcee-ai/Arcee-VyLinh)

**Encoders / embeddings / NLP toolkits**
- `BAAI/bge-m3` MIT; `AITeamVN/Vietnamese_Embedding` Apache-2.0 (568M, 2025-08-25); `bkai-foundation-models/vietnamese-bi-encoder` Apache-2.0 (135M, 764k downloads); `keepitreal/vietnamese-sbert` **no licence tag**. — [HF bge-m3](https://huggingface.co/BAAI/bge-m3); [HF AITeamVN](https://huggingface.co/AITeamVN/Vietnamese_Embedding); [HF bkai](https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder); [HF sbert](https://huggingface.co/keepitreal/vietnamese-sbert)
- `vinai/phobert-base` **MIT** vs `vinai/phobert-base-v2` **AGPL-3.0** (matters for a hosted service: AGPL network clause). — [HF phobert-base](https://huggingface.co/vinai/phobert-base); [HF phobert-base-v2](https://huggingface.co/vinai/phobert-base-v2)
- `undertheseanlp/underthesea` Apache-2.0 (word segmentation, NER, etc., pushed 2026-11-26); `vncorenlp/VnCoreNLP` licence NOASSERTION. — [GitHub](https://github.com/undertheseanlp/underthesea); [GitHub](https://github.com/vncorenlp/VnCoreNLP)

**AWS Bedrock frontier models**
- Claude (Anthropic) docs: "Claude processes input and generates output in most world languages that use standard Unicode characters"; the Global-MMLU table (Fable 5.2, Opus 5.5, Sonnet 5.5, Haiku 5.5) lists 15 languages incl. Indonesian but **not Vietnamese**; multilingual support listed as stable on Amazon Bedrock. — [Claude multilingual support](https://platform.claude.com/docs/en/build-with-claude/multilingual-support)
- Amazon Nova v1 understanding models (Premier/Pro/Lite: text+image+video in; Micro: text only) list "200+" supported languages, "Optimized for these 15 languages: English, German, Spanish, French, Italian, Japanese, Korean, Arabic, Simplified Chinese, Russian, Hindi, Portuguese, Dutch, Turkish, and Hebrew" — **Vietnamese not optimised**. Nova Sonic (speech): EN/FR/IT/DE/ES only; Nova 2 Sonic adds PT/HI (no VI). Cross-region inference includes ap-southeast-1 (Singapore). — [What is Amazon Nova](https://docs.aws.amazon.com/nova/latest/userguide/what-is-nova.html); [AWS blog Nova 2 Sonic](https://aws.amazon.com/blogs/aws/introducing-amazon-nova-2-sonic-next-generation-speech-to-speech-model-for-conversational-ai)
- Llama 4 model card: "Supported languages: Arabic, English, French, German, Hindi, Indonesian, Italian, Portuguese, Spanish, Tagalog, Thai, and Vietnamese"; input "Multilingual text and image", tested up to 5 images. — [Llama 4 MODEL_CARD](https://github.com/meta-llama/llama-models/blob/main/models/llama4/MODEL_CARD.md)

### Inferences
- A 3-day team can run small encoders (PhoBERT-base MIT, bkai bi-encoder, bge-m3) and the char-n-gram SVM on CPU; 7–8B LLM/VLMs need a GPU (or use Bedrock/API), so the "local model" story is best told with classifiers/OCR/ASR, not with self-hosting a chat LLM.
- For voice/elderly assistants: ASR is solved permissively (PhoWhisper / Whisper / Transcribe vi-VN); TTS is the licence-risk component — use a commercial API (FPT.AI/Viettel/Google) under its ToS, or declare NC model use for demo only.
- For receipt/invoice extraction, OCR (VietOCR/Paddle) + deterministic field parsers (regex for MST 10/13 digits, totals, dates) + arithmetic cross-checks (sum of lines = total, VAT rate) is the anti-wrapper core; VLM only as fallback.

### Gaps
- Pricing/hosting cost for FPT.AI, Viettel AI, Zalo, Bedrock models and GPU hosting — not found/verified; no numbers reported.
- Claude vision doc page and Bedrock model/region availability pages (Llama 4 on Bedrock, Nova 2 Lite languages) not fetched.
- No Vietnamese-specific benchmark for Claude/Nova/Qwen fetched (e.g., VMLU/ViLLM-Eval scores) — Qwen "vi performance" unverified.
- VietOCR/PaddleOCR accuracy on MC-OCR receipts not measured here.

## 4. Mapping resources → product directions and their deterministic (non-LLM) component

### Takeaway
Every candidate direction can be anchored on at least one verifiable, non-LLM engine built from the resources above; the LLM should be the explanation/UX layer. Strongest data-backed combos: **scam SMS/QR shield** (CC BY SMS corpus + QR CRC/BIN validator; URL blocklist only with permission) and **bill/merchant tools** (EVN tariff calculator, VietQR generator, MST lookup, receipt OCR + arithmetic checks).

### Cited Findings
- Char 3–5-gram SVM reaches F1 93.40% on the Vietnamese SMS scam benchmark vs PhoBERT 96.63% — a cheap, explainable baseline exists. — [SMS dataset card](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset)
- ChongLuaDao list: 541 hosts with substring "momo" and 432 with "vcb"/"vietcombank" (substring counts). — [urls.txt](https://raw.githubusercontent.com/elliotwutingfeng/ChongLuaDao-Phishing-Blocklist/main/urls.txt)
- VietQR bank list exposes BIN ↔ bank (76 entries incl. MoMo 971025); EMVCo CRC is locally reproducible. — [api.vietqr.io/v2/banks](https://api.vietqr.io/v2/banks); [vietnam-qr-pay](https://github.com/xuannghia/vietnam-qr-pay)
- MC-OCR labels SELLER/ADDRESS/TIMESTAMP/TOTAL_COST match a receipt key-info extraction task. — [HF MC_OCR2021](https://huggingface.co/datasets/tqhuyen/MC_OCR2021)
- Residential tariff is a 5-tier progressive schedule (1,901→3,844 đ/kWh excl. VAT). — [Báo Pháp Luật](https://baophapluat.vn/tu-1-11-gia-dien-sinh-hoat-con-5-bac-cao-nhat-3-844-dong-kwh.html)

### Inferences
| Resource | Product directions enabled | Deterministic / non-LLM component (anti-wrapper value) | Legal note for README |
|---|---|---|---|
| Vietnamese SMS scam dataset (CC BY 4.0) | Scam/phishing SMS & chat shield; elderly guard | char-n-gram TF-IDF + linear SVM / LR classifier, calibrated threshold, eval report (P/R/F1 on official test split) | CC BY 4.0, attribute authors |
| ChongLuaDao URL list (mirror) | Link checker in chat/SMS; QR-to-URL checker | URL extraction → domain normalisation (tldextract) → exact/suffix match; brand-impersonation rules (brand token + non-official TLD such as `.top/.vip`), edit-distance to official domains | No stated data licence → needs Chống Lừa Đảo permission or exclusion; snapshot 2024-05-16 |
| VietQR bank list + local EMVCo encoder/decoder | Payment assistant (split bill, collect money), QR scam check, merchant QR | TLV parse, CRC-16 verify, BIN→bank resolution, amount/memo/beneficiary consistency checks; static vs dynamic QR detection | API public; spec-based generation local |
| VietQR business (MST) API | Household-business tax/invoice helper; merchant verification | MST format checksum/length check + status lookup + name fuzzy-match with invoice | Third-party aggregator of GDT data; cache, declare |
| provinces.open-api.vn v2 | Address normalisation for invoices/shipping/KYC forms | Rule-based address parser mapping old→new (34-province) units | Public API; MIT DB alternative (thanglequoc) for offline |
| Vietcombank FX, PNJ gold | Personal finance (savings/gold/USD tracker), remittance calculator | Rate fetch + cache + conversion/fee math; historical diff | VCB "reference only, 1 req/5 min"; PNJ unofficial endpoint |
| EVN 2892/QĐ-BCT tariff table, Petrolimex static prices | Bill-payment assistant ("why is my bill high"), household budgeting | Progressive-tier calculator + VAT; anomaly detection vs past months | Public decision; embed with date |
| MC-OCR / VietOCR / PaddleOCR | Receipt scanning → expense categorisation; merchant bookkeeping (sổ sách hộ kinh doanh) | OCR + regex field extraction (dates, totals, MST) + arithmetic validation (line sum = total; VAT) | MC-OCR: no stated licence → permission or exclusion; OCR engines Apache-2.0 |
| PhoWhisper / Whisper / Amazon Transcribe vi-VN | Voice payment assistant for elderly; voice bill reminders | Slot-filling grammar for amounts ("hai trăm rưỡi nghìn"→250,000), bank/name entity matching against contact list; confirm-before-pay state machine | BSD-3 / Apache / MIT / AWS ToS |
| bge-m3 / bkai bi-encoder / AITeamVN embedding + vbpl legal corpus (CC BY) | Tax/invoice regulation Q&A for household businesses; fintech ops copilot (policy lookup) | BM25 + dense retrieval with citation to article/clause; rule checks (e.g. revenue thresholds) coded from the retrieved law | Models MIT/Apache; vbpl data CC BY 4.0 (legal texts) |
| banking_sentiment / Banking_QA / Customer-Support-QA | Ops copilot (complaint triage), FAQ bot | Intent/topic classifier, routing rules, SLA timers | banking_sentiment/Banking_QA: no stated licence → permission or exclusion; Customer-Support-QA: CC BY-NC (NC status of contest unclear) |
| Synthetic data (team-generated) | Transfer-memo categorisation, complaint simulation, transaction anomaly | Rule/regex memo parser ("CK tien nha T11", "TT hoa don dien"), category taxonomy, anomaly z-scores | Declare as synthetic, generator code in repo |

- Strongest "non-wrapper" narratives for judges: (a) measurable classifier + blocklist + QR validator with an evaluation table; (b) deterministic calculators/validators (tariff, QR CRC, MST, receipt arithmetic) where the LLM only explains results.
- Directions with weakest public data: transfer-memo categorisation and complaint triage (no public VN dataset) → require transparent synthetic generation.

### Gaps
- No empirical test of OCR/ASR models on Vietnamese financial documents/voice was run here (time/GPU constraints).
- Whether contest rules accept "licence unknown, research use" datasets for evaluation was not verified against the official MoMo Tech Contest 2026 rulebook.
