# Alternative product directions for MoMo Tech Contest 2026, track "Trợ lý AI"

Research date: 2026-11-28. Contest facts (theme, criteria, no MoMo API, freeze on 2026-12-03, ~3 build days, AWS multi-agent sample handed to every resourced team) come from the assignment brief and were not re-verified here.

Status labels used below:
- **[fetched]**: the page was read in full.
- **[snippet]**: only a search-result summary was seen, so the claim needs re-checking before anyone quotes it.

---

## 1. What do MoMo's users and merchants struggle with that an AI agent can act on?

### Takeaway
User and merchant counts: MoMo claims "hơn 30 triệu người dùng" and about 500k tiểu thương/doanh nghiệp. The biggest documented pains it can act on are:
- online scams, with over 8,000 tỷ đồng lost in 2025;
- small merchants still running orders, stock, accounting and cash flow by hand, now under pressure because thuế khoán ended on 1/1/2026;
- shared or recurring payments.

MoMo already ships a lot against the first and third pains: risk scoring, recipient warnings, Trợ thủ tài chính, Quỹ, Nhắc trả tiền and auto bill pay. A new idea only scores on Sáng tạo if it names a concrete gap next to these features.

### Cited Findings
**Scale**
- MoMo has "hơn 30 triệu người dùng" and supports "hơn 500.000 tiểu thương", elsewhere stated as "500.000 doanh nghiệp, tiểu thương tại 34 tỉnh/thành phố", plus "hàng trăm nghìn tiểu thương" using QR. It also serves nearly 9,000 schools, over 200 hospitals, and over 90% of public-service payments. It has over 1,000 engineers, over 200 of them AI/data specialists, and runs hundreds of AI models, with 6–7 models scoring each transaction in parallel. AI fraud detection cut fraud by over 30%. Source dated 28/11/2025 — [Đại biểu Nhân dân](https://daibieunhandan.vn/momo-ky-niem-15-nam-nguoi-khong-lo-fintech-viet-nam-dat-30-trieu-nguoi-dung-cong-nghe-ai-lam-chu-loi-van-hanh-10397472.html) [fetched]
- **Conflict on users:** Digital in Asia calls MoMo a "40M-User Wallet" and cites a 56% e-wallet share, against ZaloPay 23% and VNPay 15% (Ken Research 2025) — [Digital in Asia](https://digitalinasia.com/momo-growth-story/) [snippet]. Use the self-reported "30M+" from the official source.
- MoMo's merchant press release (11/07/2025) gives "hơn 30 triệu người dùng, hàng trăm nghìn đối tác, 70 ngân hàng và tổ chức tài chính, 300.000 điểm chấp nhận thanh toán" — [MoMo](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/bo-giai-phap-tai-chinh-tu-momo-giup-tieu-thuong-7891) [fetched]
- Vietnam has about 30 million active e-wallets, and digital payments are forecast at $178B in 2025 — e-Conomy SEA 2025 via [Vietstock](https://en.vietstock.vn/2025/11/vietnam8217s-digital-economy-to-touch-39-billion-in-2025-38-625181.htm) [snippet]

**Scam pain**
- Vietnamese lost over 8,000 tỷ đồng to online scams in 2025 (Bộ Công an figure cited by MoMo, 14/05/2026) — [MoMo press release](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/cach-lam-khac-biet-de-bao-ve-nguoi-dung-so-tu-8721) [fetched]
- A05 counted over 1,500 cyber-fraud cases with about 1,660 tỷ in losses in the first 8 months of 2025 — [Vietbao](https://vietbao.vn/index%2Ephp/print-577050.html) [snippet]. The scope differs from the full-year figure.
- **Conflict on 2024 losses:** 12,000 tỷ — [Báo Lào Cai](https://baolaocai.vn/lua-dao-mang-hinh-thanh-lang-nghe-gay-thiet-hai-12000-ty-dong-post404185.html) [snippet]; another source says 18,900 tỷ (same search, not fetched).
- **Conflict on the 2025 case trend:** cases fell 52%, attributed to biometric checks on transfers ≥10M — [CafeF](https://cafef.vn/so-vu-lua-dao-giam-52-nho-xac-thuc-sinh-trac-hoc-188261008134334757.chn) [snippet]; another source says the fall was "hơn 20%" [snippet].

**Merchant pain**
- In MoMo's survey of 203 small businesses, most still manage orders, inventory, accounting and finances manually. Named pains:
  - no tools and no skills for management, e-invoice or accounting software;
  - mismatched figures;
  - cash-flow control;
  - too little transaction data to get credit.

  Source: [MoMo, 11/07/2025](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/bo-giai-phap-tai-chinh-tu-momo-giup-tieu-thuong-7891) [fetched]
- Thuế khoán was abolished on 01/01/2026. Hộ kinh doanh must now self-declare, keep books and issue e-invoices, possibly from cash registers — [VOH](https://voh.com.vn/kinh-te/tu-112026-chinh-thuc-bo-thue-khoan-chuyen-sang-ke-khai-thue-642709.html), [VCCI](https://vcci.com.vn/tin-tuc/xoa-bo-thue-khoan-dam-bao-cong-bang-giua-cac-ho-kinh-doanh) [snippet]
- Average tax per household reportedly rises from about 670k/month under thuế khoán to 4.6M/month under self-declaration — [VietnamPlus](https://www.vietnamplus.vn/bo-ap-dung-thue-khoan-ho-kinh-doanh-buoc-vao-cuoc-choi-moi-post1042297.vnp) [snippet]
- Revenue thresholds (200M/year, 1 tỷ/year exemption from 29/4/2026 under "Nghị định 68/2026") vary between sources and are unverified — [MeInvoice](https://www.meinvoice.vn/tin-tuc/33465/xoa-bo-thue-khoan-ho-kinh-doanh/) [snippet]

### Inferences
- The best-evidenced agentic pains are:
  - "is this transfer a scam?" (consumer);
  - "turn my QR receipts, chats and orders into books, tax and invoices" (merchant).
- The merchant tax/books pain is new in 2026 and lines up with MoMo's own survey, which gives an unusually strong "why now".

### Gaps
- No public MoMo figure on CS ticket volume, on the most common complaint types, or on how many users use Quỹ, Chia tiền or auto bill pay.
- No 2025 quantitative survey of small sellers on chat/order handling pains.

---

## 2. Which Vietnamese-specific behaviours create agent opportunities?

### Takeaway
Several Vietnam-specific behaviours combine messy, unstructured input with a deterministic payment step, which is exactly where an agent adds value:
- VietQR transfers to personal accounts;
- social and video selling through Facebook, Zalo and TikTok;
- COD;
- group money (chia tiền, quỹ);
- recurring utility bills.

MoMo, however, already productised the plain versions of the group-money and bill features.

### Cited Findings
**Video and social commerce**
- Vietnam is SEA's second-largest and second-fastest-growing video-commerce market, with about 650k video-commerce sellers/stores in 2025 (+60% YoY), led by fashion — e-Conomy SEA 2025 via [Vietstock](https://en.vietstock.vn/2025/11/vietnam8217s-digital-economy-to-touch-39-billion-in-2025-38-625181.htm) [snippet]
- **Conflict on video commerce:** "$1.3B transaction volume" vs "1.3 billion transactions" [snippet]. The unit is unclear.
- E-commerce is about two-thirds of Vietnam's $39B digital economy, forecast at about $25B (+17%) in 2025 — same source [snippet]
- Facebook is used by 94% of social-commerce buyers, against Zalo 49% and TikTok 23% (Decision Lab 2024) [snippet, via search summary, primary not fetched]. Sapo 2024: Facebook Live 23%, TikTok Live 18%, Shopee Live 10% of surveyed livestream sessions [snippet].
- Bến Thành market traders gave up livestream/FB/Zalo selling after a few tries: few orders, older sellers unfamiliar with the tech, fear of losing money (09/2024) — [Tuổi Trẻ](https://tuoitre.vn/tieu-thuong-gap-kho-voi-livestream-ban-hang-nhung-chang-duoc-may-don-20240920093934257.htm) [snippet]

**COD**
- "80% khách hàng vẫn ưu tiên… ship COD" — [GHTK](https://ghtk.vn/blog/ship-cod/) [snippet; vendor blog, undated]
- Sellers bear shipping, return and lost-goods costs on bom hàng; many shops require a 10% deposit — [GHN](https://ghn.vn/blogs/tip-ban-hang/boom-hang-la-gi-cach-ngan-chan-boom-hang-cuu-don-thanh-cong), [Sapo](https://www.sapo.vn/blog/hoan-don-noi-anh-anh-cua-cac-chu-shop-va-cach-giam-ty-le-hoan-hang) [snippet]

**Group money and bills: what MoMo already has**
- **Quỹ** (renamed from Quỹ Nhóm in 07/2025): contributions from 1,000đ, non-MoMo users can contribute (QR from any bank), automatic periodic reminders, up to 3 co-managers — [MoMo](https://www.momo.vn/quy-nhom), [MoMo blog](https://www.momo.vn/tai-chinh/blog/app-chia-tien-5307) [snippet]
- **Nhắc trả tiền** and **Yêu cầu chuyển tiền** exist — [MoMo](https://www.momo.vn/tin-tuc/thong-bao/mach-ban-cach-nhac-no-tinh-te-nhan-tien-hieu-qua-5349) [snippet]
- **Chia tiền suspended:** the even-split QR "Chia tiền" in Nhận tiền was suspended from 31/08/2025. Exact wording: "kể từ ngày 31/08/2025, MoMo sẽ tạm ngừng triển khai tính năng Chia tiền và Nhận dịp đặc biệt tại mục Nhận tiền" (article dated 15/08/2025) — [MoMo](https://www.momo.vn/tin-tuc/thong-bao/chia-tien-nhom-sieu-nhanh-va-de-dang-voi-qr-tren-7811) [fetched]. Whether a home-screen "Chia tiền" still exists is unverified.
- **Auto bill pay:** monthly auto-pay of bills with a limit cap, number of periods, multiple funding sources and pre-due reminders. Since 02/2024, electricity and water bills can be shared with up to 10 followers — [MoMo](https://www.momo.vn/thanh-toan-hoa-don), [MoMo](https://www.momo.vn/tin-tuc/thong-bao/tinh-nang-moi-1-buoc-nhanh-gon-chia-se-hoa-don-5610) [snippet]
- **Receive by phone:** MoMo launched receiving money from banks by phone number in 10/2025 [snippet, search summary].

### Inferences
- **VietQR memo fields are free text.** Matching incoming transfers to orders and people is a real reconciliation problem for sellers and group organisers. It is deterministic enough to measure, but the claim that sellers struggle with it is my inference, with no survey found.
- **Itemised splitting is open.** The even-split feature being suspended leaves room for itemised, rule-based splitting ("Nam không uống bia"), which neither Quỹ nor Nhắc trả tiền does.
- **Bills are taken.** Plain "remind me to pay điện nước" is already shipped by MoMo, so it is not a differentiator.

### Gaps
- No COD bom-hàng rate for Vietnam in 2025 was found.
- No source was found on fake transfer screenshots (bill chuyển khoản giả) used against sellers, although it is a commonly discussed scam.
- No data on how often VietQR transfer memos fail to match an order.

---

## 3. What did winners of comparable Vietnamese/SEA fintech hackathons build, and what did judges reward?

### Takeaway
Public evidence is thin. The one solid data point is the VPBank Technology Hackathon 2025 Junior champion: an internal-ops AI tool (an LLM-based IaC drift analyzer). Judges rewarded effective use of AWS, real-time incident handling, a clear multi-agent architecture, and "high practical applicability at VPBank".

That pattern suggests host-company judges reward tools that fit their own operations. I found no published MoMo hackathon winners, and nothing usable on Shopee Code League, Grab, Zalo AI Challenge or GDG.

### Cited Findings
**VPBank Technology Hackathon 2025** (Junior final 02/08/2025, article 13/08/2025)
- Results:
  - Champion: "Vision of Chosen", with an LLM-Based IaC Drift Analyzer.
  - Side awards: Trailblazer Innovation, AWSome Architecture, Pitch Perfect.
  - 22 teams / 90 finalists.
- Judges came from VPBank and AWS. Criteria: technical capability, scalability, practical applicability, real-world deployability, plus presentation and rebuttal.

Source: [Thị trường Tài chính Tiền tệ](https://thitruongtaichinhtiente.vn/chung-ket-vpbank-technology-hackathon-2025-goi-ten-nhung-giai-phap-cong-nghe-xuat-sac-69620.html) [fetched]

**VPBank Senior track**
- The champion was reportedly "Doc2Contract": Bedrock (Claude), Textract and Comprehend plus FPT.AI Vietnamese document processing — [Vietnam News](https://vietnamnews.vn/economy/1731622/vpbank-accelerates-digital-transformation-through-tech-talent-recruitment-strategy.html) [snippet; photo caption only]

**Techcombank**
- HackCX-Together 2025: about 200 teams; one finalist (top 24) built an "AI banking assistant" — [finalist page](https://hng0303.github.io/achievements/techcombank-hackcx-2025/) [snippet]. The champion was not found.
- Techcombank "A.I Thực Chiến" S1 (not fintech): the champion "Converged" cut lesson-plan prep to about 15 minutes and won a 1 tỷ prize — [Lao Động](https://news.laodong.vn/thong-tin-doanh-nghiep/lo-dien-quan-quan-mua-1-ai-thuc-chien-chu-nhan-giai-thuong-len-toi-1-trieu-usd-tu-techcombank-1639595.ldo) [snippet]

**MoMo**
- MoMo ran a Generative AI Hackathon 2023, final on 03/10/2023 [snippet]. The momo.careers page now shows only an internal blog index; no winners or criteria were found — [momo.careers](https://momo.careers/generative-ai-hackathon-2023-ai-cung-co-the-xai-ai) [fetched]
- MoMo's internal "MiMir – Trợ thủ Dữ liệu với AI" won an internal Innovation Award (First Runner-up) at Tân Niên 2026 — [LinkedIn](https://vn.linkedin.com/in/nga-nguyen-buh) [snippet]
- The same momo.careers index profiles the teams behind AI Credit Scoring and "Moni AI financial assistant" [fetched]

**Generic AI hackathons**
- AI Tinkerers agent rubric: requires a working end-to-end prototype; scores low for replicating an existing demo, high for a new use case — [AI Tinkerers](https://nyc.aitinkerers.org/hackathons/h_1de1QREJyuU/entries/@sowcantcode) [snippet]
- OpenAI Build Week judged technical implementation, design/UX, impact and idea quality — [OpenAI](https://developers.openai.com/blog/build-week-winners) [snippet]

### Inferences
- **Insider tools win with host judges.** MoMo judges are likely to reward something that plainly plugs into MoMo's operations or merchant base. Internal AI assistants (MiMir, Moni) are celebrated inside MoMo, which supports the "fintech-team workspace" reframing in the theme.
- **"Multi-agent" alone will not stand out.** It was a stated plus at VPBank, but here every team gets the AWS multi-agent sample.

### Gaps
- MoMo hackathon winners and rubric details: not found.
- Shopee Code League, Grab, Zalo AI Challenge, GDG Vietnam: not researched (budget). These are mostly ML-task or Kaggle-style contests, so their relevance to product judging is likely low (unverified).

---

## 4. What makes an AI product clearly "not a GPT wrapper" in hackathon judging?

### Takeaway
No official rubric penalises "wrappers" by name; evidence is blogs and event rubrics. The consistent signals are:
- a working end-to-end prototype judges can run;
- a novel use case rather than a copied demo;
- a technical substance check that catches claimed-but-absent components.

For this contest, the swap-the-LLM test should leave at least one of these behind:
- **deterministic signals or rules** that do the decisive work;
- **a proprietary or synthetic labelled dataset**;
- **a measured eval number** (precision/recall, time saved);
- **a real action** (a payment, request or ledger write, even if simulated, executed by code and not by the LLM).

### Cited Findings
- Devfolio's AI judge for Push to Prod flags teams that "claimed a custom model and shipped a wrapper", and READMEs describing a backend the repo lacks — [Devfolio](https://devfolio.co/blog/the-discerning-machine/) [snippet]
- AI Tinkerers agent rubric: end-to-end working agent required; novelty rewarded — [AI Tinkerers](https://nyc.aitinkerers.org/hackathons/h_1de1QREJyuU/entries/@sowcantcode) [snippet]
- "The weakest variable limits the whole score" (idea, execution, impact, explanation) — [DEV Community](https://dev.to/jsb-securedme/what-ai-hackathon-winners-actually-have-in-common-1kla) [snippet]
- MoMo's own production bar: each transaction is scored in 100–300 ms over 1,000+ risk signals (29/05/2026) — [SGGP](https://www.sggp.org.vn/ai-doc-vi-kich-ban-thao-tung-tam-ly-trong-03-giay-giai-cuu-nguoi-dung-truoc-bay-lua-dao-post854985.html) [fetched]. MoMo judges therefore know what real signal engineering looks like.

### Inferences
- **Show the eval.** A visible eval card (for example "on 120 synthetic seeded cases: precision X, recall Y; median handling time down from A to B") is probably the cheapest strong anti-wrapper signal in 3 days.
- **Let code take the action.** The action step (create a payment request, write a ledger entry, freeze a simulated account) should be code-executed and logged, not narrated by the LLM.

### Gaps
- No Vietnamese-language hackathon judging write-up on this topic was found.

---

## 5. Candidate directions and scores

### Takeaway
**Recommendation (my judgment):**
- **B, the merchant sales-and-books agent:** strongest combination of novelty versus MoMo's current features, a 2026 "why now" (end of thuế khoán) and 500k merchants.
- **F, the fraud-ops copilot:** highest "speaks to MoMo judges" value, matches the workspace theme literally, but its impact is indirect.
- **A, the team's current link-check decision card:** most likely to collide with many similar shopping/anti-scam chat entries, and with MoMo's own shipped risk warnings.

All "actions" are **simulated**, because MoMo provides no API. Demo-ability is scored against:
- judges self-test online;
- the build is frozen for 8 days;
- the demo should work without login, on seeded data.

### Cited Findings (what already exists, the baseline every direction must beat)

**MoMo anti-scam**
- 1,000+ signals per transaction in 100–300 ms — [SGGP 29/05/2026](https://www.sggp.org.vn/ai-doc-vi-kich-ban-thao-tung-tam-ly-trong-03-giay-giai-cuu-nguoi-dung-truoc-bay-lua-dao-post854985.html) [fetched]
- About 29,000 suspicious transactions flagged per day, over 10,000 users warned per day, Graph Network for scam rings, Flashmask deepfake detection, ">15,000 tỷ/năm" protected — [MoMo 14/05/2026](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/cach-lam-khac-biet-de-bao-ve-nguoi-dung-so-tu-8721) [fetched]
- "Label receiver" automatically warns at the recipient step when the account shows risk; a transaction-risk "khoảng nghỉ kỹ thuật số"; a Report Scam feature — [MoMo 31/07/2026](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cung-chinh-phu-xay-dung-phan-xa-kiem-truoc-8964) [fetched]
- **Conflict on warning outcomes:** 99.5% "paused/stopped to check" (MoMo releases) vs "995 of 1,000 stopped the transaction" (SGGP). Pausing and cancelling are different claims.

**Third-party anti-scam**
- nTrust (Hiệp hội An ninh mạng quốc gia) checks phone numbers, account numbers and QR codes against a scam database, reportedly over 1M records — [Nhân Dân](https://nhandan.vn/ocop/hiep-hoi-an-ninh-mang-quoc-gia-ra-mat-phan-mem-phong-chong-lua-dao-ntrust-post821748.html), [SGGP](https://www.sggp.org.vn/ung-dung-ntrust-chong-lua-dao-truc-tuyen-tang-hieu-qua-tu-su-tham-gia-cua-nguoi-dung-post755141.html) [snippet]

**MoMo personal finance**
- Trợ thủ tài chính offers:
  - chat-based expense logging;
  - invoice photo capture in about 10 seconds;
  - overspend reminders;
  - plan recommendations;
  - partner loan approval in about 1 minute;
  - automatic blocking of abnormal transactions;
  - for merchants, logo design and promotion/discount design.

  No pay-on-behalf action is described — [MoMo](https://www.momo.vn/tro-thu-tai-chinh) [fetched]. "Moni AI financial assistant" is profiled internally — [momo.careers](https://momo.careers/generative-ai-hackathon-2023-ai-cung-co-the-xai-ai) [fetched]

**MoMo merchant tools**
- QR from any bank, transfer-alert speaker, basic sales software with delivery integration, fanpage/merchant page, POS (online/offline order sync, inventory, real-time revenue), online tax filing, e-invoice, digital signature, accounting-software sync, credit scoring for unsecured loans.
- AI is mentioned only generically — [MoMo 11/07/2025](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/bo-giai-phap-tai-chinh-tu-momo-giup-tieu-thuong-7891) [fetched]. A search found no MoMo AI sales assistant for merchants [search, absence ≠ proof].

**MoMo group and bills:** Quỹ, Nhắc trả tiền, auto bill pay and bill sharing (see section 2).

### Inferences: per-direction evaluation

Scores are my judgments (1–5).
- **ST** = Sáng tạo.
- **CL** = Chất lượng & hoàn thiện. This is a forecast of how stable and polished the demo can be in 3 days.
- **TĐ** = Tiềm năng tác động.

---

#### A. (Team's current) "Dán link, hỏi trước khi mua": consumer shopping decision card
- **User:** online shoppers buying from links (Shopee, TikTok Shop, Facebook posts).
- **Pain evidence:** the 8,000 tỷ scam losses (above); the video-commerce boom (650k sellers).
- **AI action:** reads the link (simulated catalogue), checks scam signals, budget fit and the cheapest payment method, then outputs a decision card. Its only "action" is a recommendation; it makes no payment. This makes it the weakest fit for "hành động thay người dùng".
- **Exists already:**
  - MoMo's risk warnings and Label receiver happen at payment time, not at link time;
  - nTrust does account and QR lookup;
  - platform-native buyer protection (unverified).

  Many contest teams will build a shopping or anti-scam chat on the AWS sample.
- **Wrapper test:**
  - Weak unless the team adds deterministic link and seller signals (domain age, price vs market median, prepayment-to-personal-account pattern) and a seeded eval set.
  - Scraping real Shopee or TikTok in a demo that must stay frozen and working for 8 days is risky, since anti-bot measures or layout changes can break it. Simulated links make it feel staged.
- **3-day build:** feasible.
- **Demo:** good if seeded links are provided; fragile on judge-supplied real links.
- **Scores:** ST 2 · CL 3 · TĐ 3.

#### B. Merchant "Trợ lý chốt đơn & sổ sách": sales assistant for small Facebook/Zalo/TikTok sellers and hộ kinh doanh
- **User:** MoMo's about 500k tiểu thương and the 650k video-commerce sellers.
- **Pain evidence:**
  - MoMo's 203-business survey: manual orders and accounting, mismatched figures;
  - end of thuế khoán on 1/1/2026: self-declaration, books, e-invoices; tax reportedly rising from about 670k to 4.6M per month;
  - COD and bom-hàng costs.
- **AI action:**
  1. Parses a pasted chat or screenshot from Zalo/Facebook into a structured order.
  2. Generates a VietQR with the exact amount and an order-code memo, or asks for a COD deposit.
  3. Auto-matches incoming transfer notifications (simulated bank/MoMo feed) to orders, including messy memos.
  4. Flags unmatched or fake "đã chuyển khoản" claims.
  5. Drafts the reply to the buyer.
  6. Writes a running sổ doanh thu, and at period end gives a tax estimate and an e-invoice draft.
- **Exists already:**
  - MoMo POS, sales software, tax filing and e-invoice tools exist, but nothing found does chat → order → reconciliation with AI;
  - Trợ thủ's merchant features are logo and promotion design;
  - third-party POS vendors such as Sapo/KiotViet/MISA probably have chat-commerce tools (not researched, gap).
- **Wrapper test:** strong. These parts stay deterministic and testable:
  - the order-to-payment reconciliation engine (amount, time and fuzzy memo match);
  - the tax computation;
  - a synthetic dataset of, say, 200 chats and 300 transfers with an eval of match accuracy.
- **3-day build:** feasible if real Zalo/Facebook integration is cut. Use paste/upload plus a simulated notification stream.
- **Demo:** good. Judges can paste a sample chat and press "giả lập khách chuyển khoản". The risk is that it looks like CRUD plus an LLM if the reconciliation and eval aren't shown.
- **Weaknesses:**
  - Tax rules are in flux and thresholds conflict between sources. Present the tax step as an estimate with a disclaimer.
  - Not a pure "AI" wow moment.
- **Scores:** ST 4 · CL 3 · TĐ 4.

#### C. Payment assistant "Chia bill thông minh": itemised group split that executes requests
- **User:** friend groups, roommates, office lunch groups.
- **Pain evidence:** behavioural, plus the fact that MoMo suspended the even-split Chia tiền in Nhận tiền from 31/08/2025. That suggests the feature was not a priority, which may also mean low demand.
- **AI action:**
  - photo of the receipt, plus natural-language rules ("Nam không uống bia, Lan trả trước 200k");
  - itemised split, then debt-minimising settlement;
  - creates payment requests and VietQR codes per person (simulated);
  - tracks payments and auto-nudges.
- **Exists already:** MoMo Quỹ, Nhắc trả tiền and Yêu cầu chuyển tiền; Splitwise-style apps.
- **Wrapper test:** medium. The deterministic split and settlement engine plus OCR evaluated on a set of Vietnamese receipts remain. But the novelty is mostly UX.
- **3-day build:** easy.
- **Demo:** very good, fun and fast.
- **Weaknesses:** impact is small (small amounts) and judges may call it "a feature, not a product". It also overlaps with MoMo's own roadmap.
- **Scores:** ST 3 · CL 4 · TĐ 2.

#### D. Payment assistant with an anti-scam overlap: "Hỏi trước khi chuyển" pre-transfer conversation check
- **User:** consumers about to transfer to a personal account after a chat or call (fake police, job-task scams, rental deposits, fake relatives).
- **Pain evidence:** 8,000 tỷ lost (2025); MoMo's own focus on "kiểm trước tin sau".
- **AI action:**
  - The user forwards the conversation or screenshot plus the recipient account or QR.
  - The agent classifies the scam script against a taxonomy, checks the account against a simulated blocklist, and computes a risk score.
  - It then executes the transfer (simulated), or holds it with a cooling-off timer and an "ask a trusted contact" step.
- **Exists already:** MoMo Label receiver, AI risk warnings (10k+ per day), Graph Network, Report Scam; nTrust account and QR lookup.
- **The only real gap:** MoMo scores transaction and behaviour signals, but by design does not see the chat that led to the transfer.
- **Wrapper test:**
  - Medium if the team builds a labelled Vietnamese scam-script set (for example from public police warnings) and reports precision and recall.
  - Weak if the LLM only "reads vibes".
- **3-day build:** feasible.
- **Demo:** good, with seeded scam chats.
- **Weaknesses:** judges own a far stronger production system, so the pitch must be framed explicitly as a complement (chat context) rather than as protection MoMo lacks. It is likely a crowded idea among the ~200 teams.
- **Scores:** ST 2 · CL 4 · TĐ 4.

#### E. Personal-finance agent "Autopilot dòng tiền tháng"
- **User:** salaried young users with Ví Trả Sau, bills and subscriptions.
- **Pain evidence:** weak in my sources. I found no Vietnamese data on overdraft or late-fee pain.
- **AI action:**
  - forecasts the month's cash flow from payday, recurring bills and BNPL due dates (seeded history);
  - detects the shortfall date;
  - executes a plan: schedule bills, move a surplus to savings, warn or block a BNPL purchase that would breach the plan, cancel an unused subscription (all simulated).
- **Exists already:** Trợ thủ tài chính (chat logging, invoice capture, overspend reminders), Moni AI, auto bill pay with limits.
- **Wrapper test:** medium. The deterministic forecast is backtestable on synthetic histories.
- **3-day build:** feasible.
- **Demo:** fine on seeded personas.
- **Weaknesses:** the closest to what MoMo already ships, and judges will ask "Moni does this?". Pain evidence is the thinnest of the six.
- **Scores:** ST 2 · CL 4 · TĐ 3.

#### F. "Future workspace" reframe: fraud-ops / CS copilot for MoMo's risk team
- **User:** MoMo risk analysts and CS agents handling flagged transactions and scam reports.
- **Pain evidence:**
  - about 29,000 flags per day and 10,000+ warned users per day (MoMo 2026);
  - Report Scam volume (unpublished);
  - the theme's own wording, "AI changes how fintech teams work".
- **AI action:**
  - For each case in a seeded queue, it assembles evidence from a synthetic transaction graph (money mule fan-in, new account, many victims' memos).
  - It explains in Vietnamese why the case is suspicious.
  - It proposes, and on analyst approval executes, a simulated action: label the receiver, freeze, reply to the victim with the next steps, export an A05 report template.
  - It logs time-to-decision.
- **Exists already:** MoMo's internal tooling is unknown (gap). MiMir is MoMo's internal data assistant, so MoMo does value internal AI copilots.
- **Wrapper test:** strong. These remain without the LLM:
  - graph features and rules computed in code;
  - a synthetic labelled case set;
  - measured triage precision and a time-saved metric;
  - human-in-the-loop approval with an audit log.
- **3-day build:** feasible but data-heavy. The synthetic graph generation needs about 1 day.
- **Demo:** good; judges work a queue as an analyst would.
- **Weaknesses:**
  - Beneficiaries are indirect (analysts, then protected users).
  - Judges may doubt realism without MoMo data.
  - It is the least "consumer-wow", and an internal tool may not match the "Trợ lý AI… thay người dùng" wording, where the "người dùng" here is the analyst.
  - The VPBank precedent (an internal ops tool won) is only a weak analogy.
- **Scores:** ST 4 · CL 3 · TĐ 3.

#### Summary table

| Dir | ST | CL | TĐ | Total | Main risk |
|---|---|---|---|---|---|
| A Link decision card (current) | 2 | 3 | 3 | 8 | Crowded, recommendation-only, scraping is fragile |
| B Merchant sales & books agent | 4 | 3 | 4 | 11 | Looks like CRUD unless reconciliation eval is shown; tax rules in flux |
| C Itemised bill split | 3 | 4 | 2 | 9 | "Feature, not product" |
| D Pre-transfer chat check | 2 | 4 | 4 | 10 | MoMo already ships stronger; crowded |
| E Cash-flow autopilot | 2 | 4 | 3 | 9 | Overlaps Trợ thủ / Moni; thin pain evidence |
| F Fraud-ops copilot | 4 | 3 | 3 | 10 | Indirect impact; realism without real data |

Possible hybrid (inference): B's reconciliation engine plus D's scam-script check, aimed at the **seller** side, for example flagging fake "đã chuyển" screenshots and buyer-side scams against sellers. This keeps the merchant novelty and the anti-scam overlap. Its evidence is weak, though; see gaps.

### Gaps
- I verified no competitor scan of Vietnamese chat-commerce or AI order bots (Sapo, KiotViet, MISA, Haravan, Pancake, Zalo OA). B's novelty score assumes these are not AI reconciliation agents, so check them before committing.
- No data on fake transfer-screenshot fraud against sellers, and no COD bom-hàng rate.
- MoMo's internal fraud-ops tooling and Report Scam volume are not public, so F's "pain" is inferred from the flag volume.
- What other contest teams are building is unknown. "Crowdedness" is inferred from the AWS sample being handed to everyone.
- Exact tax thresholds for hộ kinh doanh in 2026 conflict between sources.
