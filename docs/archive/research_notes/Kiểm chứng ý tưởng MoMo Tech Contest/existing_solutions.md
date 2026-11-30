# Existing solutions: AI for shopping, payment, personal finance and anti-scam (MoMo, Vietnam, global), as of 2026-11-28

Legend: [primary] = the company's own page or post. [secondary] = press, blog or aggregator. "snippet only" = seen only in a search-result summary; the page itself was not fetched. Map rows use the format: **Name**: does / doesn't. Date. Source. Tag.

## Q1. What AI features has MoMo shipped or announced (2024–2026)?

### Takeaway
MoMo already ships five things:
- An LLM chat assistant (Moni) that logs expenses by chat and gives spending analysis.
- Budgets with overspend alerts.
- AI invoice reading from photos.
- Real-time AI risk scoring on transfers and QR payments, with recipient-risk labels and a "Tài khoản có dấu hiệu rủi ro" warning at scan time.
- A Report Scam feature and campaigns with Bộ Công an.

I found no MoMo source describing a check of a shopping link, product listing or shop, a pre-purchase affordability verdict, a cheapest-payment-method recommendation, or multi-agent reasoning.

### Cited Findings
- **Rebrand to "Trợ thủ tài chính với AI"** (announced 29/10/2024, late Oct 2024). — [Tuổi Trẻ](https://tuoitre.vn/ai-giup-don-gian-hoa-viec-quan-ly-tai-chinh-20250114115949248.htm) [secondary, snippet only]; [Tinhte](https://tinhte.vn/thread/momo-tro-thanh-tro-thu-tai-chinh-voi-ai-giao-dien-moi-anh-em-dung-thu-chua.3848175/) [secondary, snippet only]
- **momo.vn/tro-thu-tai-chinh lists 7 AI features.** The page gives no dates.
  - Expense logging by chat ("Chỉ cần chat, AI ghi chép hộ khoản chi").
  - Invoice photo recognition ("chỉ cần chụp ảnh").
  - Logo design for merchants.
  - Suggestions for the best-fit service package by need and budget ("Gợi ý gói cước tối ưu nhất").
  - 1-minute loan approval from spending history (partner products).
  - Promotion planning for merchants.
  - AI security: "Tự động chặn giao dịch bất thường bằng 100+ thuật toán", with a self-reported 99.999% accuracy.
  - The page does not mention scam warnings for shopping, shopping advice, or a pre-purchase check. — [MoMo](https://www.momo.vn/tro-thu-tai-chinh) [primary]
- **Moni / Quản lý chi tiêu.**
  - Does: logs MoMo payments automatically; lets users log other spending by chat ("giúp bạn nhập chi tiêu bằng chat"); sets monthly or per-category budgets; alerts "khi bạn sắp vượt hoặc đã vượt ngân sách"; sends weekly and monthly reports.
  - Doesn't: no check at the moment before a purchase (whether to buy this item now). The page gives no date. — [MoMo Quản lý chi tiêu](https://www.momo.vn/quan-ly-chi-tieu) [primary]
- **Moni's technology.** It is a generative-AI/LLM assistant ("tận dụng sức mạnh của các Mô hình Ngôn ngữ Lớn"), driven by prompts with context and goals and personalized with MoMo Big Data. The post does not mention shopping advice, scam detection, pre-purchase budget checks or multi-agent design. The post is undated; the page footer says 2026 and image filenames suggest about July 2025. — [momo.careers blog](https://momo.careers/blog/momo-tech-pioneers-the-minds-behind-ai-advancement-doi-ngu-dung-sau-tro-ly-ao-moni-2152) [primary]
- **"Kiểm trước tin sau" press release** (31/07/2026).
  - Does:
    - "nhãn cảnh báo người nhận (Label receiver)" when a receiving account shows risk.
    - AI pre-transaction warnings to more than 10,000 users a day; "99,5% người dùng khi thấy cảnh báo đã dừng lại kiểm tra" (self-reported).
    - Real-time blocking.
    - Deepfake detection in authentication.
    - "Báo cáo lừa đảo (Report Scam)".
    - Sponsorship of the Bộ Công an "TinAI?" campaign with A05, the National Cyber Security Association (NCA) and VTV.
  - Doesn't: no check of a link, website or online shop; no mention of Tín Nhiệm Mạng or nTrust. — [MoMo press release](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cung-chinh-phu-xay-dung-phan-xa-kiem-truoc-8964) [primary]
- **Recipient labels are colour-coded green/yellow/red.** The labels draw on state lists, MoMo community reports and an AI anomaly model. — [VnExpress "MoMo cảnh báo nguy cơ lừa đảo trước khi chuyển tiền"](https://vnexpress.net/momo-canh-bao-nguy-co-lua-dao-truoc-khi-chuyen-tien-5105527.html) [secondary, snippet only, not fetched]
- **VnExpress article dated 27/11/2026** (yesterday relative to this research).
  - AI Risk Scoring rates each payment or transfer on amount, frequency, history, device, receiving account and context in "0,1 giây".
  - When a user scanned a payment QR, the app showed "Tài khoản có dấu hiệu rủi ro", which made the user recheck the order.
  - Flagged transactions then go through eKYC with liveness detection.
  - Heterogeneous Graph analysis looks for networks of mule accounts.
  - The response is tiered: block clearly risky transactions, warn when the user may be manipulated.
  - In 2025 the AI blocked about 29,000 abnormal transactions a day, roughly 15,000 tỷ VND a year (self-reported).
  - MoMo has more than 300 AI engineers and runs "hàng chục mô hình" in-house; another summary says each transaction passes through 6–7 AI models. — [VnExpress](https://vnexpress.net/ai-tao-cu-phanh-ngan-rui-ro-dong-tien-tren-momo-5148006.html) [secondary, sponsored-style]
- **MoMo proposed a multi-sector online-risk warning network.** — [thitruongtaichinhtiente.vn](https://thitruongtaichinhtiente.vn/momo-de-xuat-mang-luoi-canh-bao-rui-ro-truc-tuyen-da-nganh-87111.html) [secondary, snippet only]
- **MoMo joined the "Liên minh AI Âu Lạc".** — [Đại biểu Nhân dân](https://daibieunhandan.vn/momo-tham-gia-lien-minh-ai-au-lac-ky-lan-fintech-gop-suc-kien-tao-he-sinh-thai-ai-mang-ban-sac-viet-10377196.html) [secondary, snippet only]

### Inferences
- MoMo's scam defence works at the moment of payment, on the recipient account and the transaction, and it is very strong there. A judge from MoMo will see "AI warns that this account is risky" as already shipped. A pitch that only does recipient or account checks will score low on Sáng tạo.
- Budgets plus overspend alerts are shipped, but they react after or during spending. "Should I buy this specific item at this price, given my budget and upcoming bills?" before checkout is not documented.
- The package suggestion ("gói cước tối ưu", fitting a budget) shows MoMo already does narrow budget-fit recommendations for its own services, though not for arbitrary e-commerce products.

### Gaps
- No exact launch dates were found for Moni chat logging, invoice reading or budget alerts.
- Not searched: Ví Trả Sau details (whether there is any affordability or credit-limit nudge at checkout); MoMo engineering talks on LLM agents beyond the Moni blog; whether MoMo has any official shopping assistant inside its mini-app ecosystem.
- The green/yellow/red label detail rests on a snippet and was not fetched.

## Q2. What do Vietnamese competitors ship (wallets, banks, e-commerce, anti-scam, price comparison)?

### Takeaway
The Vietnamese players split into three groups:
- **Anti-scam lookup (link, phone or account) is well covered by free tools:** chongluadao (extension, AI site score out of 10, Zalo chatbot with screenshot analysis), nTrust/NCA (accounts, websites, phone numbers, QR codes) and Tín Nhiệm Mạng (account blacklist).
- **Banks are adding chat assistants** for spending questions, for example TPBank T'AioX.
- **Agentic payment pilots have begun:** Mastercard Agent Pay with VPBank and MB, April 2026.

I found no Vietnamese player combining a shop or listing scam check with budget fit and a payment choice.

### Cited Findings
- **chongluadao.vn Zalo AI chatbot** (21/01/2026).
  - Does: checks a pasted URL or phone number against its anti-phishing database (partners include ScamAdviser and Google Web Risk); suggests AI scanning for unlisted sites; analyzes screenshots of suspicious messages (fonts, logos, spelling, Photoshop traces); takes scam reports.
  - Doesn't: no bank account lookups and no check of a product, shop or Facebook page (it only gives general advice on those). — [ChongLuaDao blog](https://chongluadao.vn/blog/en/2026/01/huong-dan-su-dung-chatbot-ai-cua-chong-lua-dao-tren-zalo/) [primary]
- **chongluadao browser extension and web AI analysis.**
  - Does: warns when you visit dangerous or impersonating sites; the AI mode scores a site out of 10 on suspicious domain, content, links and hosting, with a claimed accuracy of up to 98% (unverified).
  - Doesn't: no budget or payment advice. — [Chrome Web Store](https://chromewebstore.google.com/detail/chongluadao/mdcemplfpeifcogglenloohjghjbigni) [primary]; [Phong Vũ](https://phongvu.vn/cong-nghe/phat-hien-website-lua-dao/) [secondary, snippet only]
- **nTrust** (National Cyber Security Association).
  - Does: free app that checks bank account numbers, websites, phone numbers and QR codes against reported data, and scans for malware.
  - Doesn't: it is a lookup of reported data, so absence from the list does not mean safe. — [ntrust.vn](https://ntrust.vn/) [primary]; [AnonyViet guide](https://anonyviet.com/huong-dan-nhan-dien-tai-khoan-ngan-hang-lua-dao-bang-ntrust/) [secondary]
- **Tín Nhiệm Mạng** (NCSC).
  - Does: the page tinnhiemmang.vn/tra-cuu-tai-khoan shows a red "Cảnh báo lừa đảo" warning for reported accounts; it also has website trust ratings.
  - Doesn't: no AI and no shopping context. — [Thư viện Pháp luật](https://thuvienphapluat.vn/chinh-sach-phap-luat-moi/vn/chong-lua-dao/51607/huong-dan-cach-tra-cuu-so-tai-khoan-ngan-hang-lua-dao) [secondary, snippet only]
- **Trend Micro ScamCheck (Vietnamese page).**
  - Does: a scam-check product marketed in Vietnam. — [Trend Micro VN](https://www.trendmicro.com/vi_vn/forHome/products/trend-micro-scam-check.html) [primary, snippet only]
- **ZaloPay.**
  - Does: publishes educational scam alerts, for example on 13/04/2026 about impersonation of police and staff.
  - Doesn't: I found no ZaloPay, VNPay or Viettel Money AI assistant in one extended search. — [ZaloPay](https://zalopay.vn/khuyen-cao-zalopay-canh-bao-lua-dao-tai-chinh-nhan-dien-nhanh-phong-tranh-hieu-qua-8356) [primary, snippet only]
- **TPBank T'AioX** (launched August 2026).
  - Does: an in-app AI assistant that uses natural language to look up transactions, give spending statistics and suggest products. — Seen in a search summary of [CafeF "Ngân hàng ứng dụng AI toàn diện" 2026](https://cafef.vn/tim-kiem-ngan-hang-ung-dung-ai-toan-dien-nam-2026-tu-nhung-thay-doi-tham-lang-den-loi-the-canh-tranh-khac-biet-188261125140259944.chn) / [Kenh14/CafeF bank race 2026](https://cafef.vn/nhung-cuoc-dua-gay-can-cua-cac-ngan-hang-nam-2026-188261126112036103.chn) [secondary, snippet only, not fetched; the summary did not say which of these links was the source]
- **Cake by VPBank and Timo.**
  - Cake: an in-house "Cake LLM" and 100+ AI models (eKYC, chatbot, credit, collections).
  - Timo: AI for spending control and goal-based savings (2025). — [GenK 01/08/2025](https://genk.vn/ngan-hang-so-viet-nhu-cake-by-vpbank-timo-tpbank-dang-dung-ai-nhu-the-nao-20250801141435371.chn) [secondary, snippet only, not fetched]
- **Techcombank.**
  - Does: an "AI-first" strategy with about 12,500 features per customer profile for personalized recommendations.
  - Doesn't: I did not confirm a consumer-facing assistant. — Same CafeF 2026 summary [secondary, snippet only]
- **Mastercard Agent Pay pilot with VPBank and MB** (announced 14/04/2026).
  - Does: the first authenticated agentic transactions in Vietnam, a real ride booking on hoppa using an Agentic Token.
  - Doesn't: it is a controlled pilot with no consumer shopping assistant. — [Tuổi Trẻ/Phụ nữ](https://tuoitre.vn/phunuonline/mastercard-thuc-day-thuong-mai-ung-dung-ai-voi-cac-giao-dich-qua-tac-nhan-ai-co-xac-thuc-dau-tien-tai-viet-nam-1101580139.htm) [secondary]; [Thời báo Ngân hàng](https://thoibaonganhang.vn/mastercard-thuc-day-thuong-mai-cac-giao-dich-qua-tac-nhan-ai-co-xac-thuc-dau-tien-tai-viet-nam-180585.html) [secondary]
- **Visa "Agentic Ready" APAC programme** with 5 Vietnam-based issuers (MB and VPBank are listed). — [VCCI News](https://vccinews.com/news/62582/visa-launches-%E2%80%98agentic-ready%E2%80%99-program-in-asia-pacific-with-5-vietnam-based-issuers-to-advance-agentic-commerce.html) [secondary]
- **TikTok Shopping Assistant** (reported 5/10/2026).
  - Does: a conversational agent for product discovery and purchase.
  - Doesn't: no information on its Vietnam availability. — Search summary; the summary did not say which result it came from. Nearest result: [webie.com.vn](https://webie.com.vn/ai-shopping-agents-vietnamese-smes-agent-ready/) [secondary, snippet only, unattributed: verify before citing]
- **Market context.** Shopee plus TikTok Shop held about 97% of Vietnamese e-commerce, with Lazada at about 3% and Tiki near 0 (Q1). — [VnExpress International](https://e.vnexpress.net/news/business/data-speaks/shopee-tiktok-shop-squeeze-tiki-almost-entirely-out-of-e-commerce-market-4877173.html) [secondary, snippet only]
- **Unofficial Chrome extensions.**
  - "ShopAI" auto-replies to seller chats on Shopee and TikTok Shop.
  - "AI Shopping Assistant" analyzes product info and reviews on Shopee, Lazada and Tiki.
  - Neither checks scam risk combined with budget. — [ShopAI](https://chromewebstore.google.com/detail/shopai-tr%E1%BB%A3-l%C3%BD-chat-shopee/chehgmefefogagmkmhndohdmmffomcjb) [primary listing, snippet only]; [AI Shopping Assistant](https://chromewebstore.google.com/detail/ai-shopping-assistant/ajalfmcbjjomclnamliamgnohklnfeom) [primary listing, snippet only]

### Inferences
- "Paste a link and get a scam verdict" is NOT novel in Vietnam. chongluadao (web, extension, Zalo bot with AI) and nTrust already do it for URLs, and NCA/NCSC do it for accounts. MoMo does it for recipient accounts at payment time.
- "Chat with an AI about my spending" is NOT novel either (MoMo Moni, TPBank T'AioX, Timo).
- Agentic payments are a live topic in Vietnam (Mastercard and Visa pilots with MB and VPBank), so judges will know the space.

### Gaps
- Not searched: ShopeePay, Lazada LazzieChat (my one search returned nothing on it), Shopee's shopper-facing AI in Vietnam, Viettel Money AI, Bkav anti-scam, checkscam.vn / admin.vn "check stk", and price-comparison tools (Beecost, Metric, websosanh). Whether any VN price tracker already pairs with scam scoring is unknown.
- The claims on TPBank, Cake, Timo, Techcombank and TikTok are snippet-level only.

## Q3. What exists globally (agentic commerce, shopping AI, scam detection)?

### Takeaway
Globally, agentic checkout protocols (AP2, ACP, UCP, Visa Intelligent Commerce, Mastercard Agent Pay) and shopping agents (Amazon, TikTok, ChatGPT) exist. AI scam checkers for links and sites also exist: Norton Genie (including inside ChatGPT) and Chrome's Gemini Nano. Consumer budget-affordability chatbots exist too (Cleo, Fincast).

Norton's own Nov 2026 research shows that AI shopping assistants recommend fake shops without warning. That gap supports a "verify before you buy" layer.

### Cited Findings
- **Google Chrome + Gemini Nano** (announced 08/05/2025, Chrome 137).
  - Does: an on-device LLM reads suspicious pages to catch tech-support scams for Enhanced Protection users; Android Chrome flags notifications as "Possible scam"; Google Messages has real-time scam detection.
  - Doesn't: it is not focused on shop or listing legitimacy and has no budget element. — [Google blog](https://blog.google/security/using-ai-to-stop-tech-support-scams-in/) [primary]; [9to5Google](https://9to5google.com/2025/05/08/chrome-enhanced-protection-gemini-nano/) [secondary]
- **Norton Genie in ChatGPT** (04/03/2026).
  - Does: an AI scam detector for texts, emails, websites and social posts, available as a ChatGPT app.
  - Doesn't: no budget or payment routing. — [Gen Digital newsroom](https://newsroom.gendigital.com/2026-03-04-The-Worlds-First-AI-Powered-Scam-Detector,-Norton-Genie,-Now-in-ChatGPT) [primary]
- **Norton Holiday Report** (05/11/2026).
  - 1 in 6 Americans fell victim to online shopping scams.
  - A $279 jacket from a fraudulent store appeared in an AI assistant's recommendations with no warning. — [Gen Digital](https://newsroom.gendigital.com/2026-11-05-Norton-Holiday-Report-2026-1-in-6-Americans-Fell-Victim-to-Online-Shopping-Scams) [primary]; [Quartz](https://qz.com/ai-shopping-tools-unfamiliar-retailers-norton-warns-112026) [secondary]
- **ScamAdviser.**
  - Does: a lookup of shop and website legitimacy from a reported-scam database (and a data partner of chongluadao).
  - Doesn't: not personal and has no budget element. — [Malwarebytes review](https://www.malwarebytes.com/solutions/best-scam-detection-tools) [secondary, snippet only]; [Cautellus comparison](https://cautellus.com/blog/best-scam-checkers-2026) [secondary, snippet only]
- **ChatGPT Instant Checkout / Agentic Commerce Protocol (ACP).**
  - Instant Checkout launched in September 2025 with Stripe and was later scaled back or retired; sources conflict between 05/03/2026 and 24/03/2026. ACP itself continues.
  - Visa and OpenAI announced on 10/06/2026 that ChatGPT agents would pay with linked Visa cards.
  - "ChatGPT Wallet", reported 13/11/2026 for US Pro users, is unverified. — From a search summary across [eco.com guide](https://eco.com/support/en/articles/14839400-what-is-agentic-commerce-the-2026-guide), [digitalapplied](https://www.digitalapplied.com/blog/agentic-commerce-standards-ucp-acp-ap2-2026-merchant-guide) and [veliu](https://veliu.com/en/blog/agentic-commerce-protocol-comparison) [secondary blogs, snippet only, conflicting dates; verify against openai.com]
- **Google AP2** (Sept 2025) and **UCP** (Jan 2026).
  - AP2 uses signed mandates for agent payment authorization.
  - One blog says AP2 was handed to the FIDO Alliance on 29/04/2026 (unverified); another says AP2 is at v0.2 with little visible merchant adoption. — Same secondary blogs as above [secondary, snippet only]
- **Visa Intelligent Commerce Connect** (08/04/2026). — Same secondary blogs [secondary, snippet only]; [stellagent](https://stellagent.ai/insights/visa-mastercard-card-network-agentic-strategy) [secondary]
- **Amazon Rufus, now "Alexa for Shopping", and Buy for Me.**
  - Renamed on 13/05/2026.
  - Scheduled Actions (28/04/2026) place orders automatically on a schedule or at a price trigger.
  - Buy for Me purchases on third-party sites; Amazon's A-to-Z guarantee does not apply there.
  - Doesn't: no scam vetting of third-party sites was found. — [Retail Dive](https://www.retaildive.com/news/amazon-ai-alexa-for-shopping/820218/) [secondary, snippet only]; [novadata](https://novadata.io/resources/news/amazon-rufus-scheduled-actions-agentic-april-2026) [secondary, snippet only]
- **Affordability chatbots.**
  - Cleo: "can I afford this" in plain language.
  - Fincast (UK): affordability answers from projected balances.
  - WealthGuru: maths for big purchases.
  - Open-source "Can I really afford this?" checks answering Yes / Stretch / No.
  - Doesn't: none of these checks scam risk or payment method. — [Rocket Money list](https://www.rocketmoney.com/learn/personal-finance/best-ai-budgeting-apps) [secondary]; [Fincast](https://fincast.co.uk/) [primary]; [WealthGuru](https://wealthguruai.com/) [primary]; [GitHub knifeojo/knife PR #5](https://github.com/knifeojo/knife/pull/5) [primary]; [isthisworthmymoney.com](https://isthisworthmymoney.com/blog/top-apps-to-check-if-you-can-afford-something-in-2026/) [secondary]
- **Klarna AI customer service** was partly reversed to a hybrid human/AI model. — [DEV Community](https://dev.to/kawsarlog/how-15-companies-are-using-ai-automation-to-cut-costs-and-grow-revenue-in-2026-4kbn) [secondary, weak]

**Verification of items cited in the prior draft**
- **Grok Bot 1.0 (xAI, 11/11/2026): CONFIRMED.**
  - xAI's own news page "Introducing Grok Bot 1.0" exists; beta was around 11/08/2026.
  - Does: shared team Bots in Slack, Microsoft Teams and video meetings; proactive task follow-up; browser use and document work.
  - It is a workplace teammate. It is NOT a consumer multi-agent debate product. One blog gives 02/11/2026 instead; treat that as an error. — [x.ai](https://x.ai/news/grok-bot-1-0) [primary, snippet only]; [datanorth.ai](https://datanorth.ai/news/grok-bot-1-0-slack-teams) [secondary]
- **ChatGPT group chats (20/11/2025): CONFIRMED.**
  - Does: global rollout to Free, Go, Plus and Pro; up to 20 people.
  - It is multiple humans plus one AI, NOT agents debating each other.
  - Unverified conflict: cryptobriefing claims a phase-out from 09/07/2026. — [OpenAI](https://openai.com/index/group-chats-in-chatgpt/) [primary]; [OpenAI on X](https://x.com/OpenAI/status/1991556363420594270) [primary]; [TechCrunch](https://www.techcrunch.com/2025/11/20/chatgpt-launches-group-chats-globally/) [secondary]; [cryptobriefing](https://cryptobriefing.com/chatgpt-group-chats-sharing-features/) [secondary, conflicting]
- **Poe group chats (17–18/11/2025; sources differ by a day): CONFIRMED.**
  - Does: groups of people chat with any of 200+ models, and several models can share one chat.
  - The 200-user cap appears only in secondary coverage. — [Poe blog](https://poe.com/blog/introducing-group-chat-for-all-poe-users) [primary]; [TechBuzz](https://www.techbuzz.ai/articles/poe-launches-group-chats-for-200-users-across-ai-models) [secondary]

### Inferences
- Checkout itself ("AI pays for you") is crowded and controlled by networks and platforms. A student team should not pitch "agent pays" as the novelty.
- Norton's finding (AI assistants surface fake shops) is the best external evidence that a "pre-purchase trust and fit check" layer has value.
- Poe's multi-model group chat is the closest shipped analogue to "several models in one conversation", but it is general-purpose and has no consumer-decision structure.

### Gaps
- Not searched: Visa and Mastercard official pages (all rows above are secondary); PayPal/Perplexity shopping; Revolut and Monzo scam-detection features; Truecaller; Klarna's shopping AI. The details of ChatGPT Instant Checkout's retirement and of ChatGPT Wallet need checking against openai.com.

## Q4. Who already does (a) a pre-purchase scam check on a link or shop, (b) an affordability check before buying, (c) multi-agent debate for consumer decisions?

### Takeaway
- **(a)** Exists: chongluadao, nTrust, ScamAdviser, Norton Genie and Chrome/Gemini check URLs and sites. MoMo checks recipient accounts and QR payees at payment time.
- **(b)** Exists globally: Cleo, Fincast and open-source tools. MoMo has budgets and overspend alerts but no documented "should I buy this item now" verdict.
- **(c)** Not found as a shipped consumer product. It exists only in research papers and commentary.

### Cited Findings
- **(a) Link and site checks.**
  - chongluadao Zalo bot, extension and AI score. — [ChongLuaDao](https://chongluadao.vn/blog/en/2026/01/huong-dan-su-dung-chatbot-ai-cua-chong-lua-dao-tren-zalo/) [primary]
  - nTrust website check. — [ntrust.vn](https://ntrust.vn/) [primary]
  - Norton Genie. — [Gen Digital](https://newsroom.gendigital.com/2026-03-04-The-Worlds-First-AI-Powered-Scam-Detector,-Norton-Genie,-Now-in-ChatGPT) [primary]
  - Chrome Gemini Nano. — [Google](https://blog.google/security/using-ai-to-stop-tech-support-scams-in/) [primary]
  - MoMo QR-scan risk warning. — [VnExpress 27/11/2026](https://vnexpress.net/ai-tao-cu-phanh-ngan-rui-ro-dong-tien-tren-momo-5148006.html) [secondary]
- **(b) Affordability.**
  - Cleo, Fincast and the knife "Yes / Stretch / No" check. — [Rocket Money](https://www.rocketmoney.com/learn/personal-finance/best-ai-budgeting-apps) [secondary]; [Fincast](https://fincast.co.uk/) [primary]; [GitHub](https://github.com/knifeojo/knife/pull/5) [primary]
  - MoMo budget alerts only. — [MoMo](https://www.momo.vn/quan-ly-chi-tieu) [primary]
- **(c) Multi-agent debate.**
  - One extended search found no shipped consumer "should I buy" debate app.
  - Closest work:
    - A study of shoppers consulting several expert-persona agents, which raised their confidence. Debate between agents is floated there but untested. — [Mantel Group](https://mantelgroup.com.au/are-you-more-likely-to-trust-an-ai-expert-with-your-shopping) [secondary]
    - A "Decider Agent" that aggregates specialist agents for e-commerce search. — [arXiv 2510.20567](https://arxiv.org/pdf/2510.20567) [primary, research]
    - A small paper claiming 67% faster decisions (methodology unverified). — [IJCTECE](https://ijctece.com/index.php/IJCTEC/article/download/473/426/868) [secondary, weak]
- **Trust data.** 74% of shoppers plan to use AI for holiday shopping, but only 15% would let an agent use their payment details (Talkdesk survey). — [agentcommerce substack](https://agentcommerce.substack.com/p/ai-agents-can-buy-can-they-make-the) [secondary]

### Inferences
- Each component alone (scam check, budget check, AI chat) is prior art. The combination at one decision point, before the payment screen, about a specific product listing, was not found:
  - shop and listing trust signals (not just URL blacklists);
  - personal budget fit from wallet data;
  - the cheapest payment route (wallet balance, Ví Trả Sau, card, vouchers);
  - an explainable decision card.
- Multi-agent debate is not shipped for consumers. It is still risky for Sáng tạo because judges may see it as an implementation detail. It is most defensible if the "agents" map to visibly different stakes, such as Scam-skeptic vs Budget-guardian vs Deal-finder, and the disagreement is shown to the user.
- The survey data suggests the pitch should be "advise and verify before you pay", not "agent pays for you".

### Gaps
- "Not found" means not found in about 25 searches. It is not proof of absence.
- Not checked: whether Shopee or TikTok Shop show any shop-risk or "seller trust" AI summary in Vietnam; whether any VN price tracker (Beecost, Metric) adds scam scoring.

## Q5. What gaps could a 3-day student prototype credibly demonstrate?

### Takeaway
The defensible novelty is not "scam check" and not "AI chat about spending", since both are shipped. It is a pre-checkout decision card for a specific product link that fuses listing and shop risk, personal budget fit and the optimal MoMo payment route, optionally with visible multi-perspective reasoning. None of this was found in MoMo, VN players or global products.

### Cited Findings
- MoMo's documented scam protection sits at the transaction and recipient layer, and its finance AI is about logging, budgets and alerts. The sources show no product-listing or shop analysis and no "buy / wait / pay with X" verdict. — [MoMo press release 31/07/2026](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cung-chinh-phu-xay-dung-phan-xa-kiem-truoc-8964) [primary]; [MoMo Quản lý chi tiêu](https://www.momo.vn/quan-ly-chi-tieu) [primary]; [momo.careers Moni](https://momo.careers/blog/momo-tech-pioneers-the-minds-behind-ai-advancement-doi-ngu-dung-sau-tro-ly-ao-moni-2152) [primary]
- VN anti-scam tools check URLs, phone numbers and accounts against databases plus AI site scoring, but not product listings or price anomalies, and not personal finances. — [ChongLuaDao](https://chongluadao.vn/blog/en/2026/01/huong-dan-su-dung-chatbot-ai-cua-chong-lua-dao-tren-zalo/) [primary]; [nTrust](https://ntrust.vn/) [primary]
- AI shopping assistants can surface fraudulent stores without warning. — [Norton Holiday Report 2026](https://newsroom.gendigital.com/2026-11-05-Norton-Holiday-Report-2026-1-in-6-Americans-Fell-Victim-to-Online-Shopping-Scams) [primary]

### Inferences
Candidate demo-able gaps, each not found in MoMo or VN sources:
1. **Listing-level scam signals for social commerce.** Examples: price far below the market median, a new shop, a mismatch between the seller's bank account name and the shop name, and a request to transfer outside the platform. Cross-check the seller's account with Tín Nhiệm Mạng or nTrust-style data and MoMo-style recipient labels. Social sellers on Facebook and Zalo who ask for bank transfers are the case where MoMo only sees the transfer, not the context.
2. **Budget fit at the item level, before checkout.** For example: "This 2.4M purchase uses 80% of your remaining entertainment budget, and rent is due in 6 days." This goes beyond MoMo's alerts at or after the threshold.
3. **Cheapest-payment routing.** Compare wallet balance, linked card, Ví Trả Sau (with its cost) and available vouchers, and recommend one. No source showed MoMo or VN competitors doing this.
4. **One explainable decision card** (Buy / Wait / Avoid), with reasons and links to evidence.
5. **Optional:** visible adversarial agents (Skeptic vs Advocate vs Budget) as the explanation UI. No shipped consumer analogue was found, but frame it as UX for trust, not as the core novelty.

What will look NOT novel to MoMo judges: a URL blacklist lookup, a recipient-account warning, chat expense logging, budget alerts, invoice OCR, "AI agent pays for you", and a group chat with AI.

### Gaps
- No direct evidence on how MoMo judges weigh multi-agent design.
- Not verified: whether MoMo's internal roadmap includes shopping-link checks. Public sources are silent, which is not proof that MoMo isn't building it.
- Not searched: MoMo Tech Contest 2026 past winners and themes, which would calibrate "Sáng tạo".
