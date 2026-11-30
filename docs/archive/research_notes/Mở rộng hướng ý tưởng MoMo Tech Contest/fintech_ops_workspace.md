# Fintech ops "Future Workspace": AI assistants for internal teams at MoMo and Vietnamese fintechs and banks

Research date: 2026-11-28. About 33 searches and fetches.

Contest facts below come from the assignment brief and were not re-verified here: the theme, the three tracks, the three criteria, judges testing online, no MoMo API, the AgentCore multi-agent sample, and the freeze after 03/12/2026.

**Evidence labels**
- **[primary]**: the organisation's own page or an official quoted directly, and the page was opened and read.
- **[primary, self-reported]**: a MoMo figure with no stated method.
- **[secondary]**: a press article that was opened and read.
- **[snippet]**: seen only in a search-result summary; re-check before quoting. For [snippet] figures, the URL was picked from the result list by title, so it is unconfirmed whether that page contains that exact figure. This affects the SIMO 688K/149/596K figures, the NĐ 340 fines, Home Credit's 12M calls and the 5,000 STRs.

**Correction to the brief.** "Nghị định 13" (ND 13/2023) appears to be replaced by Nghị định 356/2025/NĐ-CP from 1/1/2026. ND 356 guides the Luật Bảo vệ dữ liệu cá nhân 2025 (Luật 91/2025/QH15). This is [snippet] only; see section 2.

---

## 1. What has MoMo publicly disclosed about internal (employee-facing) AI tooling?

### Takeaway
MoMo has disclosed little about internal AI. What it has disclosed points to three areas:
- **Customer service.** A GenAI chatbot that MoMo says cut weekly complaints by 75%, plus a claim that GenAI frees CS staff from repetitive work.
- **Data.** MiMir, an internal "Trợ thủ Dữ liệu với AI" (NL-to-SQL plus more), which won an internal innovation award in 2026.
- **Fraud.** A real-time scoring, eKYC and graph-network stack that already AI-classifies user scam reports.

Treat CS chatbots, data and knowledge assistants, and scam-report classification as already covered at MoMo. I found no engineering.momo.vn content.

### Cited Findings

**Customer service**
- MoMo CTO Thái Trí Hùng said "AI cannot replace customer service staff". AI gives CS staff more time to prepare for and care for customers. The only CS AI he described is a customer-facing "ChatBot GenAI": it answers transaction questions, explains features and gives emergency support. The article gives no CS headcount or ticket volume. It is dated 31/10/2024, about an event on 29/10/2024. — [The Investor](https://theinvestor.vn/ai-cannot-replace-customer-service-staff-momo-exec-d13110.html) [secondary]
- After launching the AI-supported chatbot, MoMo CS "đã giảm 75% số lượng khiếu nại hàng tuần" and "mức độ hài lòng của khách hàng tăng lên 23%". There are no absolute counts. The AI is also said to lighten CS staff workload, with no tool named. Dated 13/11/2024. — [Đại biểu Nhân dân](https://daibieunhandan.vn/ung-dung-ai-de-giup-nguoi-viet-lam-duoc-nhieu-hon-voi-tien-10351809.html) [secondary; MoMo self-reported]
- MoMo's official contact page says human staff work 8h–20h and a virtual assistant answers 24/7. MoMo pushes users to "Chat AI" or in-app "Trợ giúp" because call volumes spike. This comes from a search summary of momo.vn help pages. — [momo.vn hỏi đáp](https://momo.vn/hoi-dap/cach-lien-he-voi-momo) [snippet]
- MoMo's 15-year press release (28/11/2025) names "AI Customer Care", a 24/7 chatbot for large request volumes. — [MoMo](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/15-nam-momo-hanh-trinh-chuyen-minh-cung-su-lon-8211) [snippet]

**Data, engineering and job postings**
- **MiMir.** A LinkedIn post calls it MoMo's "Trợ thủ Dữ liệu với AI", "far more than a simple Natural Language-to-SQL AI system". It won the Innovation Award (first runner-up) at MoMo New Year Party 2026 and decentralises data access and self-service. — [LinkedIn (Nga Nguyen)](https://vn.linkedin.com/in/nga-nguyen-buh) [snippet]
- **AI agents in product development.** The Head of AI & Data reportedly said MoMo uses AI agents to automate product development, cutting a feature from 5 days to 1 day. The fetch returned 403, so this is unverified. — [Brands Vietnam Tech Talks](https://www.brandsvietnam.com/congdong/topic/tech-talks-head-of-ai-data-momo-va-hanh-trinh-dua-ai-tro-thanh-ban-nang-doanh-nghiep) [snippet]
- **Job postings (search summary).** One role leads ML for "an internal LLM application that automates tasks across multiple departments". Another is a prompt engineer for "MoMo's internal AI tools". Skills listed: RAG, vector DBs, LangChain and LlamaIndex. The itviec fetch returned 403, and two momo.careers fetches returned generic pages with no job text. — [itviec MoMo Senior AI Engineer](https://itviec.com/viec-lam-it/senior-ai-engineer-python-generative-ai-llm-m_service-momo-4133), [momo.careers Senior AI Engineer (Moni)](https://momo.careers/jobs/senior-ai-engineer-moni-16201) [snippet]
- **Scale.** A Nov 2025 article (in the prior research notes) reports over 1,000 engineers, over 200 AI/data specialists, hundreds of models, and 6–7 models scoring each transaction. — [Đại biểu Nhân dân 28/11/2025](https://daibieunhandan.vn/momo-ky-niem-15-nam-nguoi-khong-lo-fintech-viet-nam-dat-30-trieu-nguoi-dung-cong-nghe-ai-lam-chu-loi-van-hanh-10397472.html) [secondary, via prior notes `alternative_directions.md`; not re-opened this session]

**Fraud and risk stack (09/07/2026)**
- AI scores transactions in real time and detects "khoảng 29.000 giao dịch bất thường mỗi ngày".
- FlashMark plus eKYC detects biometric spoofing and deepfakes.
- A "Graph Network" links accounts, devices and IPs to flag scam rings.
- Source: [MoMo × Bộ Công an](https://www.momo.vn/tin-tuc/thong-bao/momo-va-bo-cong-an-dong-hop-tac-day-lui-lua-dao-8893) [primary, self-reported]

**Scam-report flow (live page, undated)**
- The user submits a report anonymously "chỉ trong 2 phút".
- AI "đối chiếu, phân loại, đánh giá mức độ rủi ro", and bad accounts go to a "danh sách đen".
- Reporting does not freeze the account immediately.
- Counter for "30 ngày qua": "12.3K" community reports, "8.5K" transactions warned, "40 tỷ VNĐ" protected.
- Source: [MoMo Báo cáo lừa đảo](https://www.momo.vn/an-toan-bao-mat/bao-cao-lua-dao) [primary, self-reported; counter date unknown]

**Police cooperation (06/03/2026)**
- M_Service handled "hàng nghìn yêu cầu" from police in 2022–2025.
- It reviewed and blocked "hàng chục nghìn tài khoản ví điện tử có dấu hiệu vi phạm pháp luật".
- It was the first payment intermediary to connect to Cục A05's electronic system for receiving and answering Bộ Công an information requests, and to its database of flagged accounts.
- Source: [MoMo giấy khen A05](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-nhan-giay-khen-cua-cuc-a05-vi-thanh-tich-8508) [primary, self-reported]

**Risky-transaction report feature (Jul 2025)**
- "Phản ánh giao dịch rủi ro" (Tôi → Đăng nhập và bảo mật) lets a user report a suspected transfer to a scam account so MoMo can "xác minh và cảnh báo cho cộng đồng".
- The page does not say what MoMo does next for the victim: no recipient-bank contact, no police hand-off, no timeline.
- The companion "Cảnh báo tài khoản nhận tiền với AI" is in pilot, with green, yellow and red levels. It draws on authority lists, community reports and an AI behaviour model.
- Source: [MoMo 7646](https://www.momo.vn/tin-tuc/thong-bao/an-tam-giao-dich-voi-2-tinh-nang-an-toan-bao-mat-7646) [primary]

**Help centre "Sự cố khẩn cấp"**
- The section page lists only FAQ titles, such as "Tôi nên làm gì khi phát hiện giao dịch bất thường hoặc bị mất tiền trong ví MoMo?" and "Các bước tạm khóa tài khoản tự động qua tổng đài". It gives no steps on tracing, contacting the recipient, timelines or police.
- **The individual FAQ article was not opened**, so MoMo's actual after-loss guidance is unknown.
- Source: [MoMo hỏi đáp – Sự cố khẩn cấp](https://www.momo.vn/hoi-dap/an-toan-bao-mat-ctgr8/su-co-khan-cap) [primary]

**Police filing channel**
- Citizens can file a tố giác or phản ánh lừa đảo online via VNeID, including anonymously. This comes from FPT Shop guides; no official Bộ Công an guide was read. — [FPT Shop tố giác qua VNeID](https://fptshop.com.vn/tin-tuc/for-gamers/to-giac-toi-pham-online-194283), [FPT Shop phản ánh lừa đảo qua VNeID](https://fptshop.com.vn/tin-tuc/thu-thuat/cach-phan-anh-lua-dao-qua-vneid-187635) [snippet]
- A victim-side "police filing" channel therefore exists. An evidence-pack generator would feed VNeID or a police visit, not replace them.

### Inferences
- **Already taken at MoMo:**
  - "Internal knowledge or data assistant" (MiMir).
  - "CS chatbot / CS staff GenAI helper".
  - "Classify scam reports + blacklist".
  - Reproducing any of these as a student project reads as "we rebuilt what you have".
- **The visible gap is downstream of classification, but it is only lightly tested.** The three MoMo pages read describe intake and community warning, not what happens to the victim's own case: tracing, tra soát to the recipient bank, an evidence pack for police, status updates.
  - This rests on three MoMo pages and one VNeID search.
  - The specific "bị mất tiền" FAQ article and bank apps' in-app tra soát flows were not checked.
  - MoMo may run an internal case tool that is not public.
  - It is the most defensible white space found, not a confirmed gap.
- **MoMo is a heavy graph and ML shop** (29K anomalies/day, graph network). A student "fraud detection model" will not impress. An LLM layer that explains and documents cases on top of a graph is more credible.

### Gaps
- No MoMo CS headcount, ticket or chat volume, average handle time, or complaint taxonomy was found.
- No engineering.momo.vn posts on internal tools were found. The search returned none, and the domain was not fetched directly.
- No first-hand job-posting text on the "internal LLM application". It is snippet-only.
- The 12.3K/30-day counter has no date or method. It may be marketing.
- No public detail on how MoMo handles a victim's case after "Phản ánh giao dịch rủi ro".

---

## 2. What pain and volume evidence exists for each ops workflow in Vietnam (2024–2026)?

### Takeaway
The evidence is strongest for scam and fraud case handling. Several sources show a national push in mid-to-late 2026 to trace and recover scammed money faster:
- an emergency inter-bank tracing tool piloted since 06/2026, going system-wide in Q1 2027;
- a Bộ Công an and SBV tra soát/truy vết pilot under study in 11/2026;
- SIMO flagging over 600K accounts.

For CS complaints, chuyển nhầm and tra soát volume, STR counts for e-wallets, eKYC review queues, reconciliation and marketing QA, I found no hard numbers. Pain there is plausible but not evidenced.

### Cited Findings

**Scam and fraud case handling**
- Since 06/2026, SBV and Bộ Công an have piloted an emergency tool to trace and block inter-bank money flows at major commercial banks. It is to expand system-wide in Q1 2027. The goal is to "rút ngắn thời gian phản ứng khi dòng tiền lừa đảo được luân chuyển qua nhiều tài khoản, ngân hàng". Dated 07/11/2026, from a forum on 06/11. — [CafeF](https://cafef.vn/truy-vet-dong-tien-chan-lua-dao-trong-he-thong-ngan-hang-188261107160205416.chn) [secondary]
- The same CafeF article gives these figures:
  - H1/2026: "gần 1.000 vụ lừa đảo chiếm đoạt tài sản trên không gian mạng";
  - the SBV monitoring system is connected to "gần 100 tổ chức tài chính" and has flagged "hơn 668.000 tài khoản";
  - SIMO after one year: "5,8 triệu lượt" warnings, and "gần 1,9 triệu lượt" customers paused or cancelled transfers, worth "gần 7.200 tỷ đồng";
  - HDBank proposes real-time warning sharing among banks, telcos and e-wallets.
  - Source: [CafeF](https://cafef.vn/truy-vet-dong-tien-chan-lua-dao-trong-he-thong-ngan-hang-188261107160205416.chn) [secondary]
- Bộ Công an and SBV are "nghiên cứu thí điểm vận hành hệ thống tra soát, truy vết dòng tiền" to recover funds and reduce victims' losses. It is at the study stage, with no technical detail and no role yet stated for e-wallets. It repeats 668,000 flagged accounts. Dated 13/11/2026. — [LSVN](https://lsvn.vn/du-kien-thi-diem-he-thong-truy-vet-thu-hoi-tien-lua-dao-truc-tuyen-a182270.html) [secondary]
- **SIMO figures conflict by cut-off date and source:**

  | Cut-off | Figures | Source |
  |---|---|---|
  | 23/03/2026 | 149 connected units and "hơn 688.000" suspicious accounts, wallets and cards | [snippet] |
  | 29/06/2026 | about 4.6M customers warned; over 1.5M paused or cancelled transfers, worth over 5,200 tỷ | [VOV](https://vov.vn/kinh-te/chan-lua-dao-bao-ve-hon-5200-ty-dong-cua-hon-15-trieu-luot-khach-hang-post1311680.vov) [snippet] |
  | Full year 2025 | nearly 596,000 suspicious records | [snippet] |
  | 11/2026 | about 100 connected institutions and 668,000 flagged accounts | the CafeF and LSVN rows above [secondary] |

  Snippet sources: [VnBusiness SIMO](https://vnbusiness.vn/mat-than-simo-chan-dung-4000-ty-dong-nghi-ngo-lua-dao-qua-mang.html), [Thanh Tra](https://thanhtra.com.vn/tai-chinh-701717FFD/he-thong-canh-bao-simo-giup-khach-hang-chan-hon-44-nghin-ty-dong-giao-dich-799603c75.html). The differences are probably scope: accounts only versus accounts, wallets and cards, and connected units versus financial institutions. **Do not cite one figure without its date.**
- MoMo's own scam-report counter shows "12.3K" community reports in 30 days. — [MoMo](https://www.momo.vn/an-toan-bao-mat/bao-cao-lua-dao) [primary, self-reported]
- The 2025 loss figure of "hơn 8.000 tỷ đồng" is a Bộ Công an estimate for all scam types, cited on MoMo's page. — [MoMo × Bộ Công an](https://www.momo.vn/tin-tuc/thong-bao/momo-va-bo-cong-an-dong-hop-tac-day-lui-lua-dao-8893) [primary]. The prior KET_LUAN notes warn that official victim-rate series are falling.

**Account rental, mule accounts and eKYC**
- Nghị định 340/2025 (effective 9/2/2026), khoản 6 Điều 30, bans buying, selling, renting or lending payment accounts and account information. The fine is 100–150 triệu đồng for 1 to under 10 accounts.
- Criminals hire students to open accounts for 200–300k đồng, then resell them.
- Banks must re-check biometric matching and periodically test with simulated deepfake attacks.
- Sources: [Thị trường Tài chính Tiền tệ](https://thitruongtaichinhtiente.vn/loai-bo-tai-khoan-ao-tai-khoan-rac-ngan-chan-lua-dao-trong-linh-vuc-ngan-hang-86857.html), [VnEconomy](https://vneconomy.vn/xu-phat-nghiem-cac-truong-hop-mua-ban-tai-khoan-thanh-toan-cua-hoc-sinh-sinh-vien.htm) [snippet]
- Thông tư 77/2025/TT-NHNN (signed 31/12/2025, effective 01/03/2026) amends TT 50/2024 on online banking security. It applies to banks, payment intermediaries and Mobile Money providers. It adds presentation attack detection (PAD) for biometrics, biometric authentication for online payments, app-integrity checks and auto-stop on suspected tampering. MoMo published an upgrade notice for it. — [LuatVietnam](https://luatvietnam.vn/linh-vuc-khac/diem-moi-thong-tu-77-2025-tt-nhnn-ve-bao-mat-online-banking-883-106480-article.html), [MoMo TT77 notice](https://momo.vn/tin-tuc/thong-bao/momo-nang-cap-bao-mat-theo-thong-tu-77-2025-tt-8510) [snippet]
- Quyết định 2345/QĐ-NHNN (18/12/2023, effective 1/7/2024) requires biometrics above a 10 triệu đồng per-transaction threshold, or once cumulative transfers pass 20 triệu đồng/day. **The snippets disagree on the boundary**: "từ 10 triệu trở lên" (10 triệu or more) versus "trên 10 triệu" (more than 10 triệu). Check the original text. This covers e-wallet transfers, top-ups and withdrawals, and the first transaction on a new device. It has been in force since 2024, so it is not new in 2025–2026. — [Tạp chí Công Thương](https://tapchicongthuong.vn/chinh-thuc-tu-1-7-2024--chuyen-tien-tren-10-trieu-dong-phai-xac-thuc-bang-khuon-mat--van-tay-122879.htm), [MoMo QĐ 2345](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-trien-khai-thuc-hien-quyet-dinh-2345-qdnhnn-6028) [snippet]

**Tra soát, khiếu nại and chuyển nhầm**
- Thông tư 30/2025/TT-NHNN (30/9/2025) amends TT 15/2024 on non-cash payment services. Its changes cover how banks and intermediaries handle tra soát and khiếu nại, report to SBV (Vụ Thanh toán) and notify customers of case status. — [vbpl.vn TT 30/2025](https://vbpl.vn/TW/Lists/vbpq/Attachments/182565/Thông%20tư%2030-2025-TT-NHNN.docx) [snippet]
- TT 15/2024 lets customers file tra soát or khiếu nại for at least 60 days from the transaction. This comes from a Q&A dataset; verify it against the official text. [snippet]
- For a mistaken inter-bank transfer, the sender cannot cancel the order. The sender's bank sends a tra soát message to the recipient bank and cannot control how that bank handles it. Secondary guides cite up to 30 working days, or 1–3 days informally. — [Quantrimang](https://quantrimang.com/cong-nghe/tra-soat-ngan-hang-la-gi-199180), [SC NAPAS FastFund guide](https://www.sc.com/en/uploads/sites/66/content/docs/UserGuide-for-NAPAS-FastFund.pdf) [snippet]
- **No SBV, NAPAS or MoMo count of tra soát or chuyển nhầm cases was found.** [gap]

**Consumer complaints**
- In 2025, Ủy ban Cạnh tranh Quốc gia received 896 written complaints and requests. Its hotline took 14,868 calls, though another source says over 10,000. E-commerce was the largest category at 191 complaints (21.3%), mostly refunds and account locks. Financial services were "tỷ lệ nhỏ hơn", with no figure. — [Doanh nghiệp Hội nhập](https://doanhnghiephoinhap.vn/gia-tang-khieu-nai-trong-thuong-mai-dien-tu-hoan-tien-va-khoa-tai-khoan-chiem-ty-le-cao-nhat-119115.html), [VnEconomy](https://vneconomy.vn/thuong-mai-dien-tu-dan-dau-danh-sach-diem-nong-phat-sinh-tranh-chap.htm) [snippet]

**AML and STR**
- From 01/11/2025, STR reporting follows Thông tư 27/2025/TT-NHNN, which replaces TT 09/2023. Electronic STR filing to Cục Phòng chống rửa tiền has been live since 25/8/2025. — [LuatVietnam](https://luatvietnam.vn/tin-van-ban-moi/che-do-bao-cao-giao-dich-dang-ngo-lien-quan-den-rua-tien-tu-01-11-2025-186-104225-article.html), [SBV eSTR guide](https://sbv.gov.vn/documents/20117/4286772/huong_dan_estr_b645_0801.signed_0901.signed%20(2).pdf.pdf/a8f90fdb-59d2-c121-62e7-ed6733eca330) [snippet]
- **STR volume figures do not share a time frame:**
  - VCCI: the AML department receives "hàng ngàn" STRs a year, growing about 30% a year;
  - another source: since 2023, "gần 600 lượt văn bản liên quan đến hơn 5.000 báo cáo giao dịch đáng ngờ";
  - no e-wallet breakdown;
  - source: [VCCI](https://www.vcci.com.vn/tin-tuc/ngan-chan-nguy-co-rua-tien-qua-cac-lop-tai-san-moi) [snippet].

**Merchant (hộ kinh doanh) onboarding**
- From 1/3/2026, accounts used for business must be in the hộ kinh doanh's registered name. — [hatinh.gov.vn](https://hatinh.gov.vn/vi/bai-viet/tu-13-ho-kinh-doanh-phai-su-dung-tai-khoan-ngan-hang-dung-ten-dang-ky) [snippet]
- From 05/3/2026, each hộ kinh doanh must notify the tax office of every bank account and e-wallet it uses for business (Mẫu 01/BK-STK, deadline 20/4/2026), under NĐ 68/2026 and TT 18/2026/TT-BTC. — [einvoice.vn](https://einvoice.vn/tin-tuc/hkd-thong-bao-tk-ngan-hang) [snippet]
- MoMo says its QR Doanh nghiệp and Loa báo already meet the identification rules (citing TT 25/2025/TT-NHNN), and existing partners can continue. — [MoMo 8587](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cap-nhat-moi-nhat-ve-giai-phap-nhan-tien-8587) [snippet]

**Personal data protection**
- Luật BVDLCN 2025 (Luật 91/2025/QH15) and NĐ 356/2025/NĐ-CP (31/12/2025) take effect on 1/1/2026, and ND 356 replaces ND 13/2023. ND 330 adds sanctions.
- Small fintechs lose prior exemptions, consent must name purposes such as credit scoring, and data protection officer (DPO) qualifications are specified.
- No survey of fintech compliance difficulty was found.
- Sources: [EY](https://www.ey.com/vi_vn/technical/tax/tax-and-law-updates/nghi-dinh-so-356-2025-nd-cp-quy-dinh-chi-tiet-mot-so-dieu-va-bien-phap-thi-hanh-luat-bao-ve-du-lieu-ca-nhan), [Tạp chí Ngân hàng](https://tapchinganhang.gov.vn/luat-bao-ve-du-lieu-ca-nhan-nam-2025-va-nhung-tac-dong-doi-voi-linh-vuc-ngan-hang-tai-viet-nam-17211.html), [VCCI](https://vcci.com.vn/tin-tuc/luat-bao-ve-du-lieu-ca-nhan-luu-y-ve-hanh-lang-phap-ly-moi-cho-doanh-nghiep) [snippet]

### Inferences
- **The 2026 policy direction is speed of case response after a scam.** Tracing across multi-hop accounts, emergency blocking and recovery are where the regulator and police are investing. An AI that turns a messy victim report into a structured, traceable, filing-ready case matches that direction and the "Chống lừa đảo" track.
- **The regulatory wave is real but not a product on its own.** TT 77, TT 30, TT 27, NĐ 340, NĐ 356 and the hộ kinh doanh account rules are useful context: "the assistant knows TT 30/2025 tra soát duties and the TT 27/2025 STR format". A "regulation chatbot" is a wrapper.
- **No volume number for CS, tra soát, STR or eKYC review is citable.** Pitch pain with policy facts and MoMo's own counters, not invented ticket volumes.
- **Do not use 12.3K/30 days as a count of victim cases.** It counts anonymous community tips about scammer accounts. The real victim surface is "Phản ánh giao dịch rủi ro", which has no published volume. The 29K anomalies/day figure supports an analyst-workload argument (candidate B), not a victim-case argument.

### Gaps
- No complaint statistics specific to SBV or e-wallets for 2024–2026. The SBV annual or consumer-protection report was not searched.
- No count of NAPAS or bank tra soát cases, and no recovery rate for scam victims.
- No eKYC manual-review queue sizes or false-reject rates at any Vietnamese fintech.
- Not searched, so nothing found: reconciliation pain, marketing campaign QA and promo-abuse ops, and Thông tư 25/2025 merchant identification (original text not read).
- The SIMO numbers conflict; see the table above.

---

## 3. Who already does each workflow, in Vietnam and globally? (Do not assume a gap)

### Takeaway
Every workflow on the list is a sold product category. The AI-copilot versions are:
- **CS:** Zendesk Copilot, FPT AI Engage, VNPT and Viettel callbots.
- **Fraud and AML investigation and narratives:** Sardine, Unit21, Hummingbird.

MoMo has in-house versions for CS chatbots, data Q&A and scam-report classification. Among the angles checked, the one with no vendor found is **victim-side case assembly for the Vietnamese tra soát and police flow**: Vietnamese legal formats, Vietnamese chat-screenshot evidence, multi-hop wallet-to-bank tracing. This is lightly tested. Bank apps' in-app tra soát flows, MoMo's own after-loss FAQ and Vietnamese case-management vendors were not searched. Absence of evidence is not proof of a gap.

### Cited Findings

**Customer service**
- **Zendesk Copilot.**
  - Auto assist "uses a large language model (LLM) to understand the contents of submitted tickets and make suggestions", and performs actions an agent has approved.
  - Intelligent triage routes tickets and claims to save 45 seconds per ticket. The "Intent" label is renamed "Topic" from 11/6/2026.
  - Copilot "never talks to customers".
  - The add-on costs about $50 per agent per month, per a third-party blog.
  - Sources: [Zendesk AI overview](https://support.zendesk.com/hc/en-us/articles/5608652527386), [eesel Copilot guide](https://www.eesel.ai/blog/what-is-zendesk-copilot) [snippet]
- **FPT AI Engage.**
  - Used by BIDV, VIB, Sacombank, SeABank and FWD.
  - FPT claims Home Credit runs more than 12M calls/month on it, with 50% lower operating cost and 40% higher agent productivity. These are FPT's figures.
  - FPT AI Agents claims more than 120 business processes across web, app, Zalo and Facebook.
  - Eximbank partnered with FPT Smart Cloud for its call centre.
  - FPT and Salesforce opened a BFSI AI test centre in 04/2026.
  - Sources: [VnExpress FPT AI Agents](https://vnexpress.net/fpt-ai-agents-4915224.html), [Salesforce/FPT 16/04/2026](https://www.salesforce.com/ap/news/press-releases/2026/04/16/fpt-va-salesforce-ra-mat-trung-tam-thu-nghiem-va-trien-khai-cac-ung-dung-ai-trong-linh-vuc-tai-chinh-ngan-hang/), [Viettimes Eximbank](https://viettimes.vn/eximbank-hop-tac-cong-nghe-cung-fpt-smart-cloud-ung-dung-ai-vao-he-thong-tong-dai-post172458.html) [snippet]
- **VNPT and Viettel.**
  - VNPT iSense monitors QA on 100% of VinaPhone calls (telco, not banking).
  - Viettel AI sells Callbot and Cyber Callbot, which are customer-facing.
  - Viettel Money uses AI in CS.
  - No VNPT or Viettel agent-assist product for bank agents was confirmed.
  - Sources: [VnReview](https://vnreview.vn/threads/tong-dai-cua-nha-mang-giam-70-viec-giam-sat-thu-cong-nho-ai-tao-sinh.83099/), [Viettel AI Cyberbot](https://viettelai.vn/en/giai-phap/cyberbot), [SGGP Viettel Money](https://www.sggp.org.vn/viettel-money-nang-tam-phuc-vu-khach-hang-voi-cong-nghe-ai-post773342.html) [snippet]

**Fraud and AML investigation**
- **Sardine.**
  - "Atomic" narrow agents, including a Data Analyst agent and a Rule Assistant that recommends thresholds and flags weak rules.
  - Claims a 30-minute investigation drops to about 5 minutes.
  - Stresses human oversight through a case manager.
  - Named a Leader in the Forrester Wave for Financial Crime Management, Q3 2026, per its site.
  - Sources: [Sardine AI agents for fraud ops](https://www.sardine.ai/blog/AI-agents-for-fraud-operations), [Sardine agentic AI](https://www.sardine.ai/agentic-ai-for-fraud) [snippet; vendor claims]
- **Unit21.**
  - Its April 2026 guide describes fraud-investigation agents as doing evidence gathering, context assembly and narrative drafting.
  - It warns buyers about "a chatbot or summarization feature with new branding".
  - It claims 40–60% fewer false positives and investigations falling from over 30 minutes to under 5.
  - Source: [Unit21](https://www.unit21.ai/blog/ai-agents-for-fraud-detection-and-investigation-how-they-work-and-what-to-evaluate) [snippet; vendor claims]
- **Hummingbird.**
  - AI drafts SAR/STR narratives from case data and templates and checks completeness. It files to 60+ FIUs (financial intelligence units).
  - Its early ChatGPT drafts "would reveal things that were entirely fabricated", so it pivoted to "AI as editor" quality checks on investigator-written narratives.
  - The academic paper Co-Investigator AI (arXiv 2509.08380) describes a similar human-in-the-loop design.
  - Sources: [Hummingbird explorations](https://hummingbird.co/resources/our-explorations-with-ai-narrative-generation), [Hummingbird AI](https://www.hummingbird.co/ai), [arXiv 2509.08380](https://arxiv.org/pdf/2509.08380) [snippet]

**MoMo in-house**
- AI classification of scam reports and a blacklist ([MoMo](https://www.momo.vn/an-toan-bao-mat/bao-cao-lua-dao)) [primary].
- Graph network and eKYC/FlashMark ([MoMo](https://www.momo.vn/tin-tuc/thong-bao/momo-va-bo-cong-an-dong-hop-tac-day-lui-lua-dao-8893)) [primary].
- Electronic link to A05's request system ([MoMo](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-nhan-giay-khen-cua-cuc-a05-vi-thanh-tich-8508)) [primary].
- MiMir data assistant ([LinkedIn](https://vn.linkedin.com/in/nga-nguyen-buh)) [snippet].

**Contest precedent**
- The VPBank Technology Hackathon 2025 Junior champion "Vision of Chosen" built an LLM-based IaC drift analyzer, an internal-ops tool. Judges stressed practical applicability at VPBank. — [Thị trường Tài chính Tiền tệ](https://thitruongtaichinhtiente.vn/chung-ket-vpbank-technology-hackathon-2025-goi-ten-nhung-giai-phap-cong-nghe-xuat-sac-69620.html) (from prior notes)

### Inferences
- **"AI copilot for ops" is not novel in itself.** Judges from MoMo will know Zendesk- and FPT-style copilots and Sardine/Unit21-style agents. Novelty has to come from Vietnamese specifics:
  - Vietnamese chat or screenshot evidence;
  - the TT 30/2025 tra soát duty and the TT 27/2025 STR form;
  - wallet-to-bank multi-hop tracing;
  - a victim-facing status loop.
- **Hummingbird's fabrication lesson is the strongest "not a wrapper" design argument.** Every field in a generated case or STR must cite an evidence ID from deterministic tools. The LLM only writes the narrative, and a validator rejects any claim without a citation. Include a measured hallucination or unsupported-claim rate on a seeded set.
- **The VPBank precedent suggests host-company judges reward "usable at our company tomorrow".** It is one data point, not a rule.

### Gaps
- Not searched: Intercom Fin, Feedzai copilots, Genesys or Salesforce deployments in Vietnamese banks, Zalo AI and Bizfly ops products, and VNPT or FPT eKYC manual-review tooling.
- No independent evaluation of any vendor's copilot accuracy.
- Unknown whether MoMo uses a third-party case-management or CS platform internally.
- Not searched: bank apps' in-app tra soát or "báo cáo lừa đảo" flows (e.g. Techcombank, VCB, MB) and Vietnamese case-management vendors. Either could already cover candidate A's victim-side loop.

---

## 4. Candidate assessments (internal user, action, competition, 3-day codeability and self-test, why not a wrapper, track fit, risks)

### Takeaway
Only two candidates survive scrutiny:
- **A. Victim case-file agent:** scam and chuyển nhầm report → traced, filing-ready case.
- **B. Fraud-ring investigation and STR-drafting copilot**, on synthetic graph data.

They work best merged into one product with two views: victim and analyst. CS copilot and hộ kinh doanh review are weak fallbacks. Everything else is killed.

All codeability, track-fit and risk statements below are this researcher's judgement, built on the findings in sections 1–3.

### Cited Findings
- **Directly relevant MoMo surfaces:**
  - "Phản ánh giao dịch rủi ro" has no stated after-flow ([MoMo 7646](https://www.momo.vn/tin-tuc/thong-bao/an-tam-giao-dich-voi-2-tinh-nang-an-toan-bao-mat-7646)) [primary].
  - The scam report "không đồng nghĩa với việc tài khoản bị phong tỏa ngay" ([MoMo](https://www.momo.vn/an-toan-bao-mat/bao-cao-lua-dao)) [primary].
- **National tracing and recovery push:** pilot since 06/2026, system-wide in Q1 2027, plus the tra soát/truy vết pilot study ([CafeF](https://cafef.vn/truy-vet-dong-tien-chan-lua-dao-trong-he-thong-ngan-hang-188261107160205416.chn), [LSVN](https://lsvn.vn/du-kien-thi-diem-he-thong-truy-vet-thu-hoi-tien-lua-dao-truc-tuyen-a182270.html)) [secondary].
- **Vendor patterns to copy and to beat:** evidence gathering, context and narrative ([Unit21](https://www.unit21.ai/blog/ai-agents-for-fraud-detection-and-investigation-how-they-work-and-what-to-evaluate)); narrow agents ([Sardine](https://www.sardine.ai/blog/AI-agents-for-fraud-operations)); AI-as-editor ([Hummingbird](https://hummingbird.co/resources/our-explorations-with-ai-narrative-generation)) [snippet].

### Inferences

#### A. Victim case-file agent ("Hồ sơ vụ việc"): scam or chuyển nhầm report → traced, filing-ready case

**Internal user:** a fraud-ops or CS case handler at an e-wallet, plus the victim.

**Pain:** Victims arrive with messy evidence: chat screenshots, a receipt, an account number, a QR. MoMo's public flow classifies the report and blacklists the account, but shows nothing about the victim's own case. The regulator is pushing for faster multi-hop tracing.

**What the AI does:**
1. Extracts entities (account number, amount, time, platform, scam type) from pasted chat text or a receipt image.
2. Joins them to a synthetic ledger.
3. Runs a deterministic multi-hop trace: wallet → wallet → bank, with timestamps and remaining balance.
4. Checks a simulated SIMO-style or blacklist registry.
5. Computes deadlines (tra soát window, response SLA). Rule values come from TT 15/2024 and TT 30/2025 and must be verified.
6. Drafts three artefacts:
   - a tra soát request to the recipient institution;
   - a tố giác or evidence pack for police (timeline, transaction IDs, screenshots index);
   - a plain-Vietnamese status message to the victim.
7. The handler approves. A simulated "send" or "hold request" action fires and the case status updates.

**Already done by:**
- Globally, investigation agents do this for analysts (Unit21, Sardine).
- MoMo does intake and classification.
- VNeID accepts tố giác filings.
- No Vietnamese product assembling victim cases for the tra soát and police flow was found, but bank apps and Vietnamese vendors were not searched. MoMo may have an internal tool.

**Codeability in 3 days:** High.
- A synthetic ledger (SQLite, ~500 accounts, ~20 seeded scam cases including multi-hop and mule patterns).
- A trace function, a deadline calculator, an LLM extraction step with JSON-schema validation, and a narrative step constrained to cited evidence IDs.
- Templates for the three documents and a simple two-pane UI.
- Architecture: one LLM plus tools is enough. Prior notes found that judges are likely to read multi-agent as an implementation detail, not creativity, and a single agent with three tools reaches the same result faster (KET_LUAN.md). Use the AgentCore sample only as hosting. Do not pitch "multi-agent".

**Self-test by judges:**
- A no-login public demo with a "Chọn vụ mẫu" dropdown of seeded cases, plus a free-text box so judges can paste their own scam chat.
- Unknown accounts must produce "không có dữ liệu", never a guess.
- Show a scorecard: extraction accuracy and unsupported-claim rate on the seeded set.

**Why not a GPT wrapper:**
- The trace, the deadline rules and the registry lookups are code.
- The LLM only extracts and writes, and a validator blocks uncited claims.
- The output is an actionable case object with state, not a chat reply.

**Track fit:** Chống lừa đảo (strong). It also fits Trợ lý AI through the victim view, which literally acts for the user by filing and following up. Risk that judges call it off-track: low.

**Main risks:**
- MoMo may already run internal case management, so the pitch must be "the victim-side loop and filing-ready evidence".
- The real tra soát and police formats are not public, so templates are approximations; label them so.
- Legal over-claim: never promise recovery.
- Tracing on synthetic data can look trivial; seed realistic layering (split, then fan-out, then cash-out).

#### B. Fraud-ring investigation and STR-drafting copilot

**Internal user:** a fraud or AML analyst.

**Pain:** MoMo flags about 29K anomalous transactions a day and runs a graph network. Analysts must turn alerts into decisions and STRs under TT 27/2025 (in force 11/2025). STR volume is said to grow about 30% a year [snippet].

**What the AI does:**
1. Takes an alert and pulls its subgraph: accounts, devices, IPs and flows.
2. Runs deterministic detectors: fan-in/fan-out, rapid pass-through, shared device, new-account cluster.
3. Ranks hypotheses.
4. Recommends an action: freeze, step-up eKYC, or monitor.
5. Drafts an STR narrative in a TT 27-like structure, with every sentence linked to evidence.
6. "AI-as-editor" mode critiques an analyst's own draft (the Hummingbird pattern).

**Already done by:** Sardine, Unit21 and Hummingbird globally, and very likely MoMo's in-house risk team for detection. Vietnamese-language STR drafting tied to TT 27 was not found in Vietnam, but this was not searched deeply.

**Codeability in 3 days:** Medium-high. Use networkx on a synthetic graph with planted rings, rule detectors and a narrative step. Rendering the graph in the UI costs time.

**Self-test by judges:** Seeded alerts with a ground-truth answer (ring members) and a "Kiểm tra đáp án" toggle. Report precision and recall of ring-member identification on a seeded set.

**Why not a GPT wrapper:** The detectors and graph queries are code. The LLM explains and drafts, and the output is validated.

**Track fit:** An ninh mạng or Chống lừa đảo (fine). It is purely internal, so it is weak on "human-centered / hành động thay người dùng" unless paired with A.

**Main risks:**
- It competes head-on with MoMo's own 200+ AI/data staff, and judges may see a toy version of their own work.
- The exact TT 27/2025 STR form fields were not read.
- Synthetic graph realism.

**Recommendation:** Make B the analyst tab of A, not a separate product.

#### C. CS complaint triage and policy-grounded action copilot

**Internal user:** a CS agent.

**What the AI does:** It classifies the ticket by topic, urgency and scam-flag, retrieves policy, drafts a reply and proposes a bounded action (refund under X, re-send OTP, escalate to fraud). A rule engine executes the action, with approval.

**Already done by:**
- Zendesk Copilot does exactly this, including approved actions.
- FPT AI Engage and Agents serve Vietnamese banks.
- MoMo claims an AI chatbot with 75% fewer weekly complaints and GenAI help for CS staff.

**Codeability:** High. **Novelty:** Low. **Track fit:** weak for Trợ lý AI (the user is internal), with an off-track risk of medium.

**Main risk:** Judges see "Zendesk Copilot clone, and we already have this".

**Only viable as:** the routing front door of A, sending scam-tagged tickets into the case-file flow.

#### D. Hộ kinh doanh onboarding and compliance review assistant

**Internal user:** a merchant-ops reviewer, or the hộ kinh doanh itself.

**What the AI does:**
- Checks name consistency between the business registration, the account and the QR (the 1/3/2026 rule).
- Pre-fills the tax-office account notification (Mẫu 01/BK-STK).
- Flags mule-like merchant patterns.

**Already done by:** MoMo says its QR Doanh nghiệp already meets the rules. Tax and accounting vendors (MISA, Sapo and others, per prior notes) cover the hộ kinh doanh side.

**Pain evidence:** Thin. It rests on regulation only, and the 20/4/2026 deadline has passed.

**Codeability:** Medium, because document parsing is involved. **Track fit:** Trợ lý AI only if it is merchant-facing; otherwise unclear.

**Risk:** It overlaps with MoMo features and was already explored in the prior notes as the merchant assistant.

### Gaps
- The real tra soát request format and the police tố giác evidence requirements were not found publicly.
- The fields of the TT 27/2025 STR template were not read.
- Unknown whether MoMo's internal fraud-ops already has LLM case summarisation. It is plausible given the "internal LLM application across departments" posting [snippet].

---

## 5. Ranked shortlist (max 4) and killed directions

### Takeaway
1. **A+B merged:** a victim case-file agent with an analyst investigation and STR tab.
2. **A alone**, if time is short.
3. **B alone**, as an An ninh mạng fallback.
4. **C only as A's front door.**

Kill everything else.

### Cited Findings
- **Evidence that pushes A up:**
  - No after-report flow is described on the MoMo pages read ([MoMo 7646](https://www.momo.vn/tin-tuc/thong-bao/an-tam-giao-dich-voi-2-tinh-nang-an-toan-bao-mat-7646), [Sự cố khẩn cấp](https://www.momo.vn/hoi-dap/an-toan-bao-mat-ctgr8/su-co-khan-cap)) [primary]. The "bị mất tiền" FAQ article was not opened.
  - The national tracing and recovery pilots run 06/2026 to Q1 2027 ([CafeF](https://cafef.vn/truy-vet-dong-tien-chan-lua-dao-trong-he-thong-ngan-hang-188261107160205416.chn), [LSVN](https://lsvn.vn/du-kien-thi-diem-he-thong-truy-vet-thu-hoi-tien-lua-dao-truc-tuyen-a182270.html)) [secondary].
  - Weak support only: MoMo shows 12.3K reports in 30 days ([MoMo](https://www.momo.vn/an-toan-bao-mat/bao-cao-lua-dao)) [primary, self-reported]. These are anonymous tips about accounts, not victim cases, so they are not A's volume.
- **Evidence that kills directions:**
  - MiMir exists ([LinkedIn](https://vn.linkedin.com/in/nga-nguyen-buh)) [snippet].
  - MoMo claims a CS chatbot with 75% fewer complaints ([Đại biểu Nhân dân](https://daibieunhandan.vn/ung-dung-ai-de-giup-nguoi-viet-lam-duoc-nhieu-hon-voi-tien-10351809.html)) [secondary].
  - MoMo already AI-classifies scam reports ([MoMo](https://www.momo.vn/an-toan-bao-mat/bao-cao-lua-dao)) [primary].
  - MoMo is already electronically connected to A05 requests ([MoMo](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-nhan-giay-khen-cua-cuc-a05-vi-thanh-tich-8508)) [primary].
  - Zendesk and FPT copilots exist ([Zendesk](https://support.zendesk.com/hc/en-us/articles/5608652527386), [VnExpress](https://vnexpress.net/fpt-ai-agents-4915224.html)) [snippet].

### Inferences

**Ranked shortlist**

1. **"Hồ sơ vụ việc": A plus B as one product.**
   - The victim pastes a scam chat or receipt.
   - The agent extracts entities, traces money across synthetic wallets and banks, checks the registry, and computes tra soát deadlines.
   - It drafts the tra soát request, the police evidence pack and the victim status message.
   - The analyst tab shows the ring subgraph and an STR draft with evidence citations.
   - Measured on seeded cases.
   - Tracks: Chống lừa đảo (primary), Trợ lý AI (secondary). This best matches "Human Centered. AI Powered" because the same case object serves the victim and the ops worker.
2. **A alone.** The same product without the graph or STR tab. It is the safest build in 3 days.
3. **B alone (investigation and STR copilot).** It is technically strongest, but most exposed to "MoMo's risk team does this better". It is internal-only, so the human-centred story is weaker.
4. **C as the intake router.** It only matters if integrated into A. On its own it is killed.

**Killed directions**
- **Internal knowledge or data assistant (RAG over policies, NL-to-SQL):** MoMo has MiMir, which won an internal 2026 award [snippet]. It is a textbook GPT wrapper.
- **Standalone CS reply-drafting or ticket-triage copilot:** It is Zendesk Copilot and FPT AI Engage territory, and MoMo claims its own GenAI CS. Novelty is near zero.
- **Scam-report classification or blacklist:** MoMo already AI-classifies reports and runs a blacklist plus the AI recipient warning [primary].
- **Police (A05) information-request response copilot:** MoMo is already electronically connected. The volume is "hàng nghìn" over four years, which is low. The data is not simulatable credibly.
- **eKYC manual-review and deepfake detection:** It needs real face or ID data and computer vision in 3 days. MoMo has FlashMark and eKYC, and VNPT and FPT sell eKYC. It is not an LLM-shaped problem.
- **Regulatory-compliance chatbot (TT 77 / TT 30 / NĐ 356 Q&A):** It is a wrapper, fits no track well, and law firms and EY/PwC already publish summaries. Keep the regulation knowledge as a feature inside A, not as the product.
- **Hộ kinh doanh onboarding review (D):** The evidence is thin, MoMo says it is compliant, and it overlaps with the earlier merchant-assistant research. Deadlines have passed.
- **Reconciliation, marketing-campaign QA, promo-abuse review:** Not researched (no evidence obtained), not disproved. No pain evidence and poor track fit, so they are not worth the 3 days.
- **Fraud detection model ("our ML catches fraud"):** MoMo runs 6–7 models per transaction and flags 29K anomalies a day. A student model loses on credibility.

**How this relates to the team's existing direction (KET_LUAN.md, local file)**
- **KET_LUAN Hướng A** is a *pre-transfer* assistant. It reads the chat at the moment of payment, scores it and acts: prefill, delay or block. At high risk it makes "Một chạm tạo báo cáo lừa đảo có cấu trúc". KET_LUAN also **killed "Copilot cho đội vận hành chống gian lận của MoMo"**: no real data, off its chosen Trợ lý AI track, indirect impact.
- **The A+B shortlist here is post-loss.** The money is already gone, and the case must be traced and filed. It is the same domain, input type (chat text or screenshot) and engine shape ("LLM đọc hiểu, code quyết định"), at a different moment.
- **A is new versus KET_LUAN only in the post-loss loop:** tracing, tra soát and police drafts, victim status. B is essentially the ops copilot KET_LUAN already killed, and nothing found here overturns that kill. B's only new support is the 29K anomalies/day figure and the STR rule change (TT 27/2025).
- **Practical reading:**
  - Option 1: if KET_LUAN's kill test on Hướng A passes, A here is at most a slide-level extension ("after the block, the same case object becomes a tra soát/tố giác pack").
  - Option 2: if Hướng A's kill test fails (e.g. MoMo or TPBank already warn on message content), A here is a candidate pivot that reuses the same extraction engine and eval set. It moves to the Chống lừa đảo track.
- **Do not build B as a standalone** unless the team deliberately reverses KET_LUAN's kill.

**What MoMo judges likely value (inference)**
- Usable at MoMo tomorrow (the VPBank precedent).
- A clear human-in-the-loop step.
- Measured accuracy on a seeded set.
- Honest "không có dữ liệu" behaviour.
- A visible action, not just text.
- No claim to replace their in-house models.
- No reuse of MoMo's own headline numbers as if they were independent evidence.

**Track-fit caveat**
- An internal-ops tool sits awkwardly with the Trợ lý AI wording "hiểu nhu cầu và hành động thay người dùng".
- Pick the Chống lừa đảo track and keep a victim-facing surface, so "user" is not only an employee.

### Gaps
- Not verified: whether 2026 Tech Contest judges include fraud or risk staff (versus product or engineering staff).
- No published MoMo contest winners to calibrate against.
- The real tra soát, police and STR templates are not public, so artefacts will be approximations and must be labelled as such in the demo.
- A's white space is lightly tested. Next checks:
  1. Open MoMo's FAQ article "Tôi nên làm gì khi phát hiện giao dịch bất thường hoặc bị mất tiền trong ví MoMo?".
  2. Check the in-app tra soát and scam-report flows of 2–3 bank apps.
  3. Check what VNeID's tố giác form asks for.
