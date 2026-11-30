# Global super-app / wallet AI-agent features (2025–2026) with no Vietnamese equivalent: what could be transplanted into MoMo

Research date: 2026-11-28. About 38 search/fetch calls.

Evidence labels:
- **[primary]**: page fetched from the company's own site.
- **[secondary]**: news or trade article fetched and read.
- **[snippet]**: seen only in a search-engine summary. The page was not opened, so dates and numbers may be wrong.

Contest facts (theme, tracks, no MoMo API, ~3 build days, AgentCore multi-agent sample) come from the brief and were not re-verified here.

---

## 1. What does MoMo's own assistant (Moni / Trợ thủ tài chính) already execute via chat?

### Takeaway
On public pages, MoMo's chat assistant does three things: it logs expenses, answers questions about spending, and **pays bills inside the chat**. No public MoMo page describes top-up, transfer, booking or subscription actions done through chat. That is not proof they don't exist, so the team must open the app and test before claiming a gap.

### Cited Findings
- MoMo's spending-management page describes the "Chatbot Trợ lý chi tiêu của MoMo" (it never names it "Moni"). Its listed features are:
  - "Truy vấn các thông tin chi tiêu trên MoMo qua chat"
  - "ghi chép & thanh toán hóa đơn qua chat"
  - "nhập chi tiêu bằng chat"
  - "Theo dõi chi tiêu bất thường"
  
  Top-up, booking, transfer and subscriptions are **not** described as chat actions. — [momo.vn/quan-ly-chi-tieu](https://www.momo.vn/quan-ly-chi-tieu) [primary]
- **Conflict:** the earlier note `alternative_directions.md` (same repo) says Trợ thủ tài chính describes "no pay-on-behalf action". The quan-ly-chi-tieu page contradicts that for bill payment. Treat "Moni can pay bills via chat" as the current public claim. — [momo.vn/quan-ly-chi-tieu](https://www.momo.vn/quan-ly-chi-tieu) [primary]
- MoMo's llms.txt lists these AI features:
  - Chat expense logging
  - Data-plan choosing ("chọn gói cước")
  - Invoice entry from photos
  - Loan review
  - Blocking unusual transactions
  - An AI-suggested "Trung Tâm Tài Chính"
  
  There is no mention of agents, voice, subscription management by AI, or an AI roadmap. — [momo.vn/llms.txt](https://www.momo.vn/llms.txt) [primary]
- A how-to article says Moni is reached through the "Trợ thủ AI - Moni" entry and tracks and analyses spending and gives finance advice in chat. — [dienmaycholon.com](https://dienmaycholon.com/kinh-nghiem-mua-sam/cach-su-dung-tro-thu-chi-tieu-ai-moni-tren-momo) [snippet]
- MoMo repositioned itself as "trợ thủ tài chính với AI" in Oct 2024. The relaunch listed "Thanh toán hóa đơn AI" ("giúp tự động hóa trải nghiệm thanh toán"), a "Trợ lý ChatBot GenAI" for support, "Trợ thủ AI Moni – Cố vấn tài chính cá nhân" and "MoMo AI Protection". None was described in enough detail to tell whether the GenAI chatbot handles complaints or tra soát. — [cellphones.com.vn](https://cellphones.com.vn/sforum/vi-dien-tu-momo-cong-bo-loat-tinh-nang-ai) [secondary]
- A 2026 AI Awards article credits Moni with helping users "tìm thông tin, tiếp cận dịch vụ và xử lý nhu cầu tài chính hằng ngày". It names no new 2026 capability. — [doanhnhan.baophapluat.vn](https://doanhnhan.baophapluat.vn/cu-dup-cua-momo-tai-ai-awards-2026-kien-tao-trai-nghiem-tai-chinh-so-an-tam-an-toan.html) [snippet]
- "Không rành công nghệ" transfer features (20/08/2025) are all **non-voice**:
  - Copy-paste to prefill
  - AI recipient-trust colour (xanh/vàng/đỏ)
  - Auto-categorisation
  - Recurring-transfer reminders
  - Multi-source transfer
  
  — [momo.vn](https://www.momo.vn/tin-tuc/thong-bao/khong-ranh-cong-nghe-van-co-the-chuyen-khoan-de-7826) [primary]
- On 09/06/2026 MoMo launched "Liên Kết Thanh Toán: Quản lý mọi dịch vụ đăng ký chỉ trong một nơi". It lets users:
  - View all linked services on one screen
  - Set daily or per-transaction limits ("Thiết lập hạn mức theo ngày hoặc theo giao dịch")
  - Pause payments ("Cho phép thanh toán" toggle)
  - Cancel a link
  - Mark recurring payments for reminders
  
  No AI is mentioned. — [momo.vn](https://www.momo.vn/tin-tuc/thong-bao/lien-ket-thanh-toan-momo-quan-ly-moi-dich-vu-dang-8834) [primary]

### Inferences
- Any idea of the form "chat → MoMo pays a bill" is **already shipped**. "Chat → MoMo pays a single service" is very likely to be judged as "Moni does this".
- No public MoMo page shows **multi-step errands** (book + pay + remind), an **agent acting under a delegated mandate**, or **post-incident handling** (complaints, refunds). These are the safest places to look for novelty.

### Gaps
- MoMo's 2025–2026 AI roadmap statements: I found none, either from CEO interviews or from a Techday keynote.
- Whether Moni can top up, transfer or book via chat in the current app version. This needs a 5-minute in-app check.

---

## 2. Global features studied: what they do, evidence, VN equivalent, transplantability

### Takeaway
Most global "AI does it for you" features fall into three groups:
- **Already in VN:** bill pay via chat, prefill transfers, subscription and link management, family sub-wallets with limits, and Grab's concierge and shopping agent.
- **Thin:** voice transfer.
- **Not applicable:** bill negotiation.

In VN I found no equivalent (desk-level only) for (a) **an AI agent acting under a scoped per-task mandate**, (b) **AI-run dispute and tra soát case handling**, and (c) **multi-step health errands that book and pay**.

### Cited Findings

#### 2.1 Agent spending wallets with delegated mandates (WeChat Pay AI专属卡, Alipay AI Wallet / AI Pay, UPI Reserve Pay, Mastercard Agent Pay)

**What it is**
- **WeChat Pay "AI专属卡" (17/06/2026).** A card inside 微信零钱 built for payments made by AI agents.
  - The user opens it separately and moves money in.
  - The agent "不获取用户的账户密码等关键信息，也不直接动用主账户资金".
  - Spending must stay within user-set bounds. Every order needs confirmation on the phone before the card is debited.
  - The only agent connected so far is Tencent's WorkBuddy. In a reporter's test, WorkBuddy summoned 美团生活助手 to buy a group deal, then paid from the card after phone confirmation.
  
  — [Sina Finance 17/06/2026](https://finance.sina.com.cn/tech/roll/2026-06-17/doc-inictaev6080098.shtml) [secondary]
- **Alipay AI Pay.** Ant press release dated 23/02/2026:
  - More than 100M users, "the first AI-native payment product" to reach that.
  - More than 120M transactions in the week of 5–11/02/2026.
  - Used inside agents such as Qwen, Luckin Coffee mini-programs and Rokid glasses.
  
  — [PYMNTS](https://www.pymnts.com/mobile/2026/alipay-ai-payment-health-apps-top-100-million-users/) [secondary]
- **Alipay "AI Wallet" (May 2026).** Found by searching "AI Wallet" in the Alipay app. Users "manage agent tasks before and during checkout and review spending after payment". It launched alongside Token Pay and an "Agentic Commerce Trust Protocol". — [BusinessWire 26/05/2026](https://www.businesswire.com/news/home/20260526337824/en/Alipay-Launches-Next-Generation-AI-Payment-Infrastructure-Debuts-AI-Wallet-and-Token-Pay-to-Power-Agentic-Economy) [snippet; the page returned 403]
- **Ant International "Agentic Mobile Protocol".** Launched April 2026 with 10 Alipay+ wallets (1.5B accounts) and 7 acquirers, plus a Know-Your-Agent framework with Visa and Mastercard. TechWire Asia says the commitments are narrower than the framing suggests. — [techwireasia](https://techwireasia.com/2026/09/agentic-payments-ant-international-amp-phase-one-wallets/) [snippet]
- **India: NPCI + Razorpay + OpenAI agentic UPI pilot (Oct 2025).**
  - The agent initiates the payment. The user gives consent and authenticates in their UPI app.
  - The rails are **UPI Reserve Pay**, which blocks an amount for a designated merchant, and **UPI Circle**, which delegates authentication.
  - Partners: Axis and Airtel Payments Bank, with Bigbasket as the first merchant.
  - Extended to Claude on 20/02/2026 for Zomato orders.
  - No user numbers were found.
  
  — [Razorpay newsroom](https://razorpay.com/newsroom/razorpay-npci-and-openai-come-together-to-launch-agentic-payments-ushering-in-ai-driven-commerce-at-national-scale/) [snippet]; [Business Today 09/10/2025](https://www.businesstoday.in/tech-today/news/story/razorpay-npci-openai-launch-pilot-for-agentic-payments-where-ai-powered-shopping-meets-upi-497545-2025-10-09) [snippet]
- **Kakao Pay.** Released a Payment MCP and Agent Toolkit in Aug 2025, and is testing stablecoin settlement for agents. There is no consumer agent-payment launch. — [kakaocorp](https://www.kakaocorp.com/page/detail/11749) [snippet]

**VN equivalent (checked, not assumed)**
- **Mastercard Agent Pay pilot with MB and VPBank** (published 16/04/2026). One ride booking through hoppa "trong môi trường thí điểm có kiểm soát", using a token plus Mastercard Payment Passkeys. The article mentions no consumer spending limits and no public availability. — [Báo Đầu Tư](https://baodautu.vn/mastercard-thuc-day-thuong-mai-ung-dung-ai-voi-cac-giao-dich-qua-tac-nhan-ai-co-xac-thuc-dau-tien-tai-viet-nam-d571117.html) [secondary]
- **MoMo Liên kết thanh toán** has per-service daily and per-transaction limits plus pause and cancel. That is a mandate engine for **merchants**, not for AI agents. — [momo.vn 09/06/2026](https://www.momo.vn/tin-tuc/thong-bao/lien-ket-thanh-toan-momo-quan-ly-moi-dich-vu-dang-8834) [primary]
- **Napas, VNPay and ZaloPay** leaders, at a 2026 card-association seminar, called for open connections and unified safety standards for AI agents. These are statements, not products. — [viettimes](https://viettimes.vn/ai-agent-se-thay-doi-cach-thanh-toan-the-co-mat-di-post206800.html) [snippet]
- **MoMo Gia Đình (closest overlap).** This sub-wallet structure already exists for **family members**. The structure:
  - "1 Ví Chính có thể mở đến 5 Ví Phụ".
  - The Ví Chính sets per-transaction and per-day limits for each Ví Phụ, from 500.000đ to 10.000.000đ, and tops them up.
  - A Ví Phụ cannot link a bank, use Ví Trả Sau, take loans or open savings.
  - The page does not mention AI or agents.
  
  So the "isolated pocket with limits" half of the WeChat AI专属卡 is already MoMo plumbing. What is missing is an agent as the holder, plus per-task scope (category, merchant, expiry, whitelist). — [momo.vn/vi-momo-gia-dinh](https://www.momo.vn/vi-momo-gia-dinh) [primary]
- **Also overlapping:** the earlier repo note lists MoMo auto bill pay with limits. That is already cap-bounded automatic execution for the bill-pay step. — `alternative_directions.md` (this repo)
- **Regulation.** Circular **53/2026/TT-NHNN** on AI in banking took effect 15/11 (2026). Its stance: "AI không thay thế thẩm quyền và trách nhiệm của con người". Providers stay liable for AI-made decisions and cannot blame the system's autonomy. A BUV expert said it is still unclear which transaction types AI may execute. The article does **not** say whether a confirm step satisfies the circular. — [VnBusiness 14/10/2026](https://vnbusiness.vn/neu-ai-tu-dong-thuc-hien-giao-dich-ai-chiu-trach-nhiem-khi-co-sai-sot.html) [secondary]
- **Verdict:** in 4 checks I found no VN consumer wallet that lets an **AI agent** hold a scoped, per-task mandate. The checks were:
  - the Mastercard pilot article;
  - MoMo Liên kết;
  - MoMo Gia Đình;
  - one combined ZaloPay/VNPay/Viettel search, which was not checked against official pages.
  
  The novelty is the **agent and the mandate scope**, not the pocket. The pocket already exists as MoMo Gia Đình's Ví Phụ, and a MoMo judge may say "đây là Ví Phụ cho AI". Turn that into a strength: it plugs into existing MoMo rails.

**What the agent does (transplant)**
- The user gives an errand, for example: "đặt 2 vé CGV tối thứ 7 dưới 250k, nạp 100k cho mẹ, trả tiền điện".
- The agent plans the steps and requests a **mandate** for the task: a cap, allowed merchant categories, an expiry and a recipient whitelist.
- It prepares each payment from an isolated "Ví AI" pocket, modelled on a Ví Phụ.
- **Default: the user confirms every debit with one tap.** This matches the WeChat card, which confirms every order, and Revolut AIR, which needs biometrics for sensitive actions.
- The mandate engine blocks anything outside the mandate **before** it reaches the confirm screen, and tells the user why.
- It writes a per-task ledger the user can review afterwards, which is Alipay AI Wallet's "review after payment".
- **Optional, and flagged as going beyond the sourced products:** auto-pay without confirm for small in-mandate debits. Only UPI Reserve Pay [snippet] pre-blocks funds for a merchant. Every other product found confirms each payment.

**VN-specific adaptation**
- The pocket is funded from the MoMo wallet, the same way a Ví Chính tops up a Ví Phụ.
- Mandate categories map to MoMo's real services: điện/nước/internet, nạp ĐT, vé xem phim, học phí.
- Recipient whitelists suit the "nạp cho bố mẹ" and "chuyển tiền nhà" habits.
- **Inference:** keeping a human confirm on each debit is the safer reading of Circular 53/2026, since the provider stays liable. The source does not say confirm-per-debit is sufficient. It also fits the An ninh mạng angle.

**Codeability in 3 days (simulated data):** high.
- Deterministic core: a mandate/policy engine (cap, MCC, expiry, velocity, whitelist), a simulated service catalogue with prices, the ledger, and a confirm screen.
- The LLM only plans and fills slots.

**Why not a GPT wrapper**
- Swap the LLM and the policy engine, the ledger and the safety eval remain.
- The eval set would include prompt-injection and upsell attacks, for example a fake "merchant" message saying "thêm combo 500k". The metric is that the engine blocks 100% of out-of-mandate debits whatever the LLM outputs.

**Risks**
- Judges may read it as "infrastructure" and not see human impact. Demo it with a real persona, for example a busy worker doing errands for elderly parents.
- MoMo may already be building this internally (unknown).
- Scope creep across many services. Keep to 3–4 simulated services.

#### 2.2 Payment-help / dispute agent (NPCI "UPI Help", BHIM "MyUPI")

**What it is**
- **NPCI "UPI Help" (Oct 2025, pilot).** An AI assistant for transaction queries, complaints and **mandate management**.
  - It is integrated with **UDIR** (UPI Dispute Resolution), so it can pass transaction details to the issuing bank.
  - Users can view every active AutoPay mandate and pause, resume or revoke them.
  - Access is via banks and DigiSaathi, with UPI apps later.
  - No usage numbers were found.
  
  — [Outlook Money](https://www.outlookmoney.com/banking/upi-help-ai-assistant-for-helping-users-solve-payment-queries-and-monitor-complaints) [snippet]; [GKToday](https://www.gktoday.in/npci-launches-ai-powered-upi-help-to-streamline-digital-payment-assistance) [snippet]
- **BHIM "MyUPI" (Sept 2026).** NBSL added a conversational assistant to BHIM for UPI support and mandate management. — [Business Today 22/09/2026](https://www.businesstoday.in/latest/economy/story/bhim-app-gets-myupi-ai-assistant-with-247-multilingual-upi-support-key-features-explained-557091-2026-09-22) [snippet]

**VN equivalent**
- **MoMo** has a static FAQ category "Sự cố và khiếu nại" (bank link, top-up/withdraw, payment, promotions) and a CSKH complaint process. I found no AI agent that files or tracks tra soát. — [momo.vn hỏi đáp](https://www.momo.vn/hoi-dap/su-co-va-khieu-nai-ctgr7) [snippet]
- **MoMo's "Trợ lý ChatBot GenAI"** exists, but its scope is undocumented, so it may already cover part of this. — [cellphones](https://cellphones.com.vn/sforum/vi-dien-tu-momo-cong-bo-loat-tinh-nang-ai) [secondary]
- **Mistaken transfers (chuyển nhầm).** A search summary says police (Công an Gia Lai) advise a manual process: call the bank and prepare time, amount, receiving account, transfer content and transaction ID. — source page not identified [snippet]
- **Co-opBank "C-Agent"** (19/01/2026): a search summary describes it as a general web chatbot, not a dispute tool. — source page not identified [snippet]
- **Mandate half of UPI Help:** already covered in VN by MoMo Liên kết thanh toán. — [momo.vn](https://www.momo.vn/tin-tuc/thong-bao/lien-ket-thanh-toan-momo-quan-ly-moi-dich-vu-dang-8834) [primary]
- **Verdict:** the dispute half looks like a gap, but **"VN gap partially unverified"** because MoMo's GenAI CS bot was not tested.

**What the agent does (transplant)**
- The user says "nạp tiền điện thoại bị trừ tiền mà chưa nhận" or "chuyển nhầm 2 triệu".
- The agent pulls the matching transaction (simulated) and classifies the case: pending vs failed vs wrong recipient vs merchant non-delivery.
- It tells the user what to do immediately, for example "đừng chuyển lại". It also flags "refund" scam calls, which links to the Chống lừa đảo track.
- It assembles a **case file** (time, amount, ID, recipient, evidence screenshots), files it to the correct party (MoMo CS, partner bank or merchant), and tracks status with reminders.

**VN-specific adaptation**
- Chuyển nhầm via Napas 24/7 is a common VN case.
- So is "trừ tiền chưa gạch nợ" for bill pay.
- Fake "hoàn tiền" callers prey on people who post complaints publicly.

**Codeability:** high.
- Deterministic core: an issue taxonomy, a rule table (issue → owner → required fields → next step), a case-file generator, and a status state machine.
- Simulated transaction log.

**Why not a GPT wrapper**
- The routing table and case state machine are product logic.
- Eval: N labelled complaint texts scored on correct classification and complete case-file fields.

**Risks**
- It is post-incident, so judges may see it as a CS cost-saver rather than "future of work". Mitigation: frame it as a two-sided workspace, consumer agent plus a pre-filled case on the CS agent's screen. That fits the theme's "Workspace".
- I found no VN SLA or regulation text for tra soát timelines. Don't cite one without checking.
- MoMo may already automate this internally.

#### 2.3 Health errands agent (Ant 阿福/AQ, Alipay Ah Bao)

**What it is**
- **Ant AQ health app.**
  - Reached 100M users in July 2025. — [BusinessWire 28/07/2025](https://www.businesswire.com/news/home/20250728416057/en/Ant-Groups-AI-Healthcare-Manager-AQ-Hits-100-Million-Users-Accelerating-Tech-Inclusion-Through-AI-Powered-Innovations) [snippet]
  - More than 100M users over CNY 2026. — [PYMNTS](https://www.pymnts.com/mobile/2026/alipay-ai-payment-health-apps-top-100-million-users/) [secondary]
- **Renamed 阿福 in Dec 2025.**
  - Features: 预约挂号, 云陪诊, and 报告解读 (photo or PDF, with red/yellow/blue/green priority).
  - Ant claims 150M users served.
  - QuestMobile third-party data: about 28.97M MAU in June 2026.
  - Beijing Friendship Hospital's agent "谊小益" was connected in Aug 2026 for booking, AI escort, report lookup and **门诊缴费** (outpatient payment).
  
  — [woshipm](https://www.woshipm.com/?p=6444922) [snippet]; [bbtnews 19/08/2026](https://www.bbtnews.com.cn/2026/0819/602684.shtml) [snippet]; [sina 02/11/2026](https://news.sina.cn/sx/2026-11-02/detail-inixiuew7207472.d.html?vt=4) [snippet]
- **Alipay "Ah Bao" (16/06/2026).**
  - An agent reached by swiping right on the home screen, with access to more than 10,000 services.
  - Examples: ride-hailing, food, appliance repair, and EV charging with ranked stations and in-flow payment.
  - Initially invitation-only.
  - Hospital booking without queues was stated as a goal (Li Jun) but is not confirmed as an Ah Bao feature.
  
  — [The Paypers](https://thepaypers.com/payments/news/alipay-launches-ai-agent-interface-to-provide-one-billion-users-with-daily-services) [secondary]; [Yicai Global](https://www.yicaiglobal.com/news/ant-launches-ai-native-alipay-app-as-chinese-tech-giants-race-to-build-super-ai-apps) [snippet]
- **Zhixiaobao (支小宝).** Launched Sept 2024, so it is a predecessor and outside the 2025–2026 window.
  - Ordering, taxi and ticket booking through Alibaba services.
  - A 2024 review found it sometimes gave irrelevant answers.
  
  — [BusinessWire 04/09/2024](https://www.businesswire.com/news/home/20240904932587/en/Ant-Group-Launches-AI-Powered-Mobile-App-Zhixiaobao-at-2024-INCLUSIONConference-on-the-Bund) [snippet]; [TechNode](https://technode.com/2024/10/04/a-first-look-at-zhixiaobao-app-can-it-become-your-ai-life-companion/) [snippet]
  
  A search summary also says Zhixiaobao requires manual confirmation for transfers and payments. — source page not identified [snippet]

**VN equivalent**
- MoMo handles hospital fee payment. Its 2021 announcement covered 149 hospitals, and booking and payment exist at some hospitals (for example Đại học Y Dược TP.HCM).
- At Chợ Rẫy, the flow starts in the hospital's own app and then hands a payment code to MoMo.
- I found no AI agent that books and pays.

— [momo.vn 1764](https://www.momo.vn/tin-tuc/tin-tuc-su-kien/thanh-toan-cac-dich-vu-y-te-bang-momo-1764) [snippet]; [momo.vn Chợ Rẫy](https://www.momo.vn/thanh-toan-momo-benh-vien-cho-ray) [snippet]

The verdict is **"AI health errand gap plausible, unverified"**. I did not check hospital apps, Medpro or YouMed for AI booking.

**What the agent does**
- The user says "con bị sốt, đặt khám nhi sáng mai gần nhà, BHYT".
- The agent picks a hospital or slot (simulated), books it, prepays the fee from MoMo, adds a reminder, and lists the documents to bring (BHYT, CCCD).
- After the visit, it pays the outpatient bill and logs the expense.

**Codeability:** medium. It needs simulated hospitals, slots, BHYT rules and prices, and the deterministic core is only booking and constraint matching.

**Why not a GPT wrapper:** only weakly defensible. The deterministic part is slot and constraint matching (time, distance, BHYT tuyến, price) plus a payment step. Without real hospital data it looks like a scripted demo. It gets stronger as a scenario run under the mandate engine in 2.1.

**Risks**
- Medical-advice liability. Never triage symptoms and keep the agent to logistics.
- Judges may see it as outside MoMo's core.
- I found no VN pain data on hospital queues.
- It overlaps with Mandate Wallet (2.1). Health could serve as the **demo domain** for 2.1 instead of a separate product.

#### 2.4 Shopping list → cart agent and dining concierge (Grab GrabX 2026)

**What it is** (GrabX, 08/04/2026; 13 AI features)
- **Grab Shopping Agent:** takes a photo, voice note or typed list and builds a checkout-ready cart across merchants with smart substitutions.
- **Grab AI Assistant:** a conversational concierge for dining recommendations and bookings.
- **Group Ride:** AI sequences pickups and splits fares.
- **Virtual Store Manager:** turns merchant CCTV into an operations layer.
- **Driver AI Assistant.**

— [Grab press release](https://www.grab.com/sg/press/others/grab-unveils-13-ai-powered-experiences-at-grabx-2026-as-southeast-asias-intelligent-everyday-guide/) [primary]

**VN equivalent**
- VIR's availability table says Grab AI Assistant will roll out to Vietnam "by the end of the year". It also lists the Shopping Agent as already available, with Group Ride in Vietnam in Q3 2026. — [VIR 08/04/2026](https://www.vir.com.vn/ai-to-power-grabs-latest-offerings-150181.html) [secondary]
- **Conflict:** a Malaysian outlet says the Shopping Agent launches in Singapore by May 2026 and Malaysia in Q3. — [soyacincau](https://soyacincau.com/2026/04/08/grabx-2026-grab-rolls-out-13-new-ai-powered-features-for-rides-food-and-travel/) [snippet]
- **Verdict:** Grab is shipping or about to ship this in Vietnam. **Not a gap.**

**Grab AI Call-A-Ride (beta):** phone-line voice booking for seniors. It was not in the fetched press release. — [Grab SG press](https://www.grab.com/sg/press/others/grab-pilots-ai-powered-call-service-to-make-ride-booking-easier-for-seniors/) [snippet]

#### 2.5 Voice / image transfer (Nubank "Pix com IA")
- **What it is:** Pix sent by audio, text or an image with name and amount. Nubank claims up to 60% faster transactions. There is a WhatsApp channel, and the final password confirm is always done by the user. — [Nubank newsroom](https://nu.com/en/newsroom/consumers/nubank-leverages-ai-to-scale-pix-operations) [snippet]
- **Scale:** 10M MAU by Q1 2026. — [MobileTime 14/05/2026](https://www.mobiletime.com.br/noticias/14/05/2026/pix-ia-nubank-10-mi/) [snippet]
- **Initial WhatsApp limits:** a search summary says R$800 per transaction and R$2,400 per day (2025). — source page not identified [snippet]
- **VN:** MoMo copy-paste prefill and TPBank ChatPay are the same shape as this, and the brief already ruled them out. MoMo's public pages show no voice transfer. — [momo.vn 7826](https://www.momo.vn/tin-tuc/thong-bao/khong-ranh-cong-nghe-van-co-the-chuyen-khoan-de-7826) [primary]
- **Verdict:** the voice-only increment is too thin. **Killed.**

#### 2.6 Subscription cancel, bill negotiation and cash-flow autopilot (Rocket Money, Cleo, Revolut AIR, Klarna)
- **Rocket Money.** All figures are self-reported:
  - 90% negotiation success rate.
  - $105 average saving per bill.
  - Fee of 35–60% of first-year savings.
  - Motley Fool says most users find negotiation not worth the cost.
  
  — [Rocket Money](https://www.rocketmoney.com/learn/personal-finance/does-rocket-money-work) [snippet]; [CNBC Select](https://www.cnbc.com/select/best-bill-negotiation-services/) [snippet]
- **Cleo Autopilot (05/02/2026).** US waitlist. Plans, moves savings and controls spending. Permissions and limits are unpublished. — [Cleo blog](https://web.meetcleo.com/blog/introducing-autopilot) [snippet]
- **Revolut AIR (09/04/2026).** Rolled out to UK customers (13M+). Covers spending insights, card controls, subscriptions, trip budgets and buying eSIMs. Sensitive actions need biometric approval. — [Revolut](https://www.revolut.com/news/revolut_enters_new_era_of_money_intelligence_with_launch_of_ai_assistant/) [snippet]
- **Klarna AI assistant (19/11/2026, waitlist).** Handles discovery, purchase, returns, bookings (dining to childcare), tracking items awaited, filing receipts, and drafting emails for user approval. — [The Paypers](https://thepaypers.com/payments/news/klarna-launches-ai-assistant-for-shopping-returns-and-bookings) [secondary]
- **VN:** MoMo Liên kết thanh toán (06/2026) already gives one-screen view, limits, pause and cancel for subscriptions linked to MoMo. — [momo.vn](https://www.momo.vn/tin-tuc/thong-bao/lien-ket-thanh-toan-momo-quan-ly-moi-dich-vu-dang-8834) [primary]
  - The only residue is that cancelling the link is not cancelling at the merchant. A search summary of a MoMo help page says some partners require cancelling on their side. — source page not identified [snippet]
  - Cash-flow autopilot overlaps option "E" in `alternative_directions.md`, which already scored lowest.
- **Bill negotiation:** I found no VN analogue. **(Inference, not verified):** VN electricity and water tariffs are state-set, and telco plans are prepaid, so there is little to negotiate.
- **Verdict:** all killed for the contest.

#### 2.7 Other items seen (not transplant candidates)
- **Paytm:**
  - Consumer app revamp with Perplexity-powered search and "Playback" (spending as a rap song).
  - Paytm Checkin AI travel booking.
  - Enterprise "Paytm Intelligence".
  - These are gimmicks or B2B. — [Business Today 11/11/2025](https://www.businesstoday.in/amp/technology/news/story/paytm-revamps-its-app-with-ai-powered-tools-digital-gold-rewards-and-cleaner-interface-501649-2025-11-11) [snippet]
- **Kakao Pay "AI Coach"** (beta 04/08/2026): an advice agent. — [asiae](https://view.asiae.co.kr/en/article/2026080410010454694) [snippet]
- **Toss:** a Toss Bank consultation agent and an "AI interest-rate-cut service" (Feb 2026). This last one could be a transplant (an agent that files "yêu cầu giảm lãi suất" for loans), but it was not researched further. — [asiae](https://cm.asiae.co.kr/en/article/2026022609205464924) [snippet]
- **Meituan "小美" ↔ Tencent 元宝:** a search summary says they will connect so that local-life requests in Yuanbao trigger Meituan delivery, as disclosed on a Meituan earnings call. It also says WeChat can forward chats to 元宝 to summarise and create to-dos (May 2026). — source page not identified [snippet]

### Inferences
- Every launch with a documented confirm step keeps a human confirm on each payment:
  - WeChat card: per order, phone confirm.
  - Nubank: password on every Pix.
  - Revolut AIR: biometrics for sensitive actions.
  - UPI pilot: consent plus UPI authentication.
  
  Alipay's confirm model was not verified. Only UPI Reserve Pay pre-blocks funds for a merchant.
- **Inference:** VN's Circular 53/2026 keeps providers liable for AI decisions. A demo with "mandate blocks out-of-scope, user confirms each debit" is the safest pitch. Pitching full autonomy works against both global practice and the circular.
- The global differentiator is no longer the chat. It is the **permission layer** (isolated pocket, mandate, post-hoc review) and the **service graph** (10,000 services). Students can build the former credibly; they cannot build the latter.

### Gaps (not searched in this pass; do not fill from memory)
- GCash/Maya (PH), GoTo/Gojek "Dira", PhonePe, Google Pay India, Hello UPI voice payments.
- PayPay (Japan), Monzo, Chime, Amazon Alexa+.
- OpenAI Instant Checkout, Perplexity and Google agentic checkout.
- ZaloPay, Viettel Money and VNPay AI assistants. One combined search found no agentic feature, but no official pages were checked.
- Hospital apps (Medpro, YouMed) for AI booking.
- Usage or impact numbers for UPI Help, the Razorpay agentic pilot, and Alipay AI Wallet.

---

## 3. Ranked shortlist (max 4) and killed ideas

### Takeaway
The ranking is desk-level only: about 40 calls, and many sources are snippets.

- **#1, the strongest transplant, is "Ví Ủy Quyền AI".** An AI agent runs errands from a Ví-Phụ-style pocket, with a per-task mandate engine and per-debit confirmation. It draws on the WeChat AI专属卡, Alipay AI Wallet and UPI Reserve Pay. Its novelty against VN is the **agent plus scoped mandate**, not the pocket, which MoMo Gia Đình already has.
- **#2, the safest alternative, is the tra soát/dispute agent.**
- **#3, health errands,** works best as a demo domain inside #1.

### Cited Findings
Evidence is in section 2. The key points per item:

**1. "Ví Ủy Quyền AI": errands executed under a mandate**
- **Source:**
  - WeChat AI专属卡: isolated pocket with a confirm on each order. — [Sina 17/06/2026](https://finance.sina.com.cn/tech/roll/2026-06-17/doc-inictaev6080098.shtml) [secondary]
  - Alipay AI Pay: 100M users, and 120M transactions in the week of 5–11/02/2026. — [PYMNTS](https://www.pymnts.com/mobile/2026/alipay-ai-payment-health-apps-top-100-million-users/) [secondary]
  - Alipay AI Wallet. [snippet]
  - UPI Reserve Pay and Circle. [snippet]
- **VN check:** in 4 checks I found no VN consumer wallet that lets an AI agent hold a scoped per-task mandate.
  - The Mastercard–MB/VPBank token pilot is a controlled environment only. — [Báo Đầu Tư 16/04/2026](https://baodautu.vn/mastercard-thuc-day-thuong-mai-ung-dung-ai-voi-cac-giao-dich-qua-tac-nhan-ai-co-xac-thuc-dau-tien-tai-viet-nam-d571117.html) [secondary]
  - **Overlap:** MoMo Gia Đình Ví Phụ already gives per-transaction and per-day limits. — [momo.vn](https://www.momo.vn/vi-momo-gia-dinh) [primary]
  - **Overlap:** MoMo Liên kết gives per-merchant limits. — [momo.vn](https://www.momo.vn/tin-tuc/thong-bao/lien-ket-thanh-toan-momo-quan-ly-moi-dich-vu-dang-8834) [primary]
  - **Overlap:** auto bill pay with limits, per the earlier repo note.
- **Action:**
  1. Plan a multi-service errand.
  2. Create a mandate (cap, category, expiry, recipient whitelist).
  3. Block out-of-mandate steps deterministically.
  4. Present in-mandate debits for one-tap confirm (default).
  5. Keep a per-task ledger.
  
  Auto-pay without confirm is an optional extension beyond the sourced products.
- **Deterministic part:** the policy engine, a simulated service catalogue, the ledger and the state of each task.
- **Eval:** about 30 adversarial cases (prompt injection from "merchant" text, upsell, over-cap, wrong recipient, expired mandate). Target: 0 out-of-mandate debits whatever the LLM outputs.
- **One-click demo:** "Cuối tuần lo việc cho bố mẹ". The agent:
  1. Pays the parents' electricity bill.
  2. Tops up mom's phone with 100k.
  3. Books 2 movie tickets under 250k.
  
  A fake merchant message then injects "thêm combo 500k". The engine blocks it, explains why, and the ledger shows everything.
- **Tracks:** Trợ lý AI, with a security angle.
- **Risks:**
  - It reads as infrastructure, so lead with the persona.
  - A judge may say "Ví Phụ + Moni đã có". The answer is that neither lets an agent act on a scoped task.
  - MoMo internal roadmap unknown.

**2. "Trợ lý tra soát": dispute and complaint case agent**
- **Source:** NPCI UPI Help with UDIR integration (Oct 2025 pilot) [snippet] and BHIM MyUPI (Sept 2026) [snippet].
- **VN check:** "partially unverified".
  - MoMo has a static "Sự cố và khiếu nại" FAQ. [snippet]
  - MoMo's GenAI CS chatbot has undocumented scope. — [cellphones](https://cellphones.com.vn/sforum/vi-dien-tu-momo-cong-bo-loat-tinh-nang-ai) [secondary]
- **Action:**
  1. Classify the issue (pending, failed, wrong recipient, merchant non-delivery).
  2. Give immediate safe steps and warn about fake "hoàn tiền" callers.
  3. Build the case file.
  4. Route it to the right party.
  5. Track status with an SLA timer and nudge.
- **Deterministic part:** taxonomy, routing table and case state machine.
- **Eval:** a labelled complaint set, scored on classification accuracy and case-file completeness.
- **One-click demo:** "chuyển nhầm 2 triệu lúc 23h" and "nạp ĐT bị trừ tiền chưa nhận", with a CS-side screen showing the pre-filled case.
- **Risks:**
  - Post-incident framing.
  - Possible MoMo internal overlap.
  - No VN tra soát SLA source was found, so don't cite one.

**3. Health errand agent (book + pay + remind)**
- **Source:**
  - 阿福: booking, 云陪诊 and report reading. Claims 150M users; QuestMobile puts it at ~29M MAU in June 2026. [snippets]
  - 谊小益 (Aug 2026): booking plus 门诊缴费. [snippet]
- **VN check:** "plausible, unverified".
  - MoMo pays hospital fees and has some booking flows (2021 sources). [snippets]
  - I found no AI agent. Medpro and YouMed were not checked.
- **Recommendation:** use it as a scenario inside #1, not standalone.
- **Risks:** medical-advice liability (keep it to logistics) and data simulation effort.

**Not ranked: Toss "AI interest-rate-cut service".** Only a headline was seen and what it does is a guess, so it is listed under section 2.7. Research it before considering it.

### Killed
- **Voice or image transfer (Nubank Pix com IA, 10M MAU [snippet]):** same shape as the already-ruled-out prefill transfer and ChatPay.
- **Chat bill pay:** MoMo already does "thanh toán hóa đơn qua chat". — [momo.vn](https://www.momo.vn/quan-ly-chi-tieu) [primary]
- **Chat top-up as a standalone idea:** it is not publicly described on MoMo's pages, but the single-service increment over chat bill pay is too thin to be a concept.
- **Subscription manager or cancel (UPI Help mandates, Rocket Money, Revolut AIR):** MoMo Liên kết thanh toán (09/06/2026) covers view, limits, pause and cancel. [primary]
- **Bill negotiation (Rocket Money):** I found no VN analogue. The claim that the market is absent is an inference.
- **Cash-flow autopilot (Cleo):** overlaps Moni and Trợ thủ. It scored lowest in the earlier `alternative_directions.md`.
- **List-to-cart shopping agent and dining concierge (Grab):** Grab is rolling these out in VN in 2026. — [VIR](https://www.vir.com.vn/ai-to-power-grabs-latest-offerings-150181.html) [secondary]
- **Agentic payment protocols (Alipay+ AMP, Kakao MCP, x402):** infrastructure with no consumer demo value. A student team can't show ecosystem reach.
- **Ah Bao-style "10,000 services in one chat":** it can't be simulated credibly in 3 days, and it collapses into the generic multi-agent chat that the AgentCore sample produces.
- **Paytm Playback, Kakao AI Coach:** gimmick or advice-only, not "acts on behalf".

### Inferences
- #1 and #3 combine well: the health errand becomes one scenario under the mandate wallet.
- #2 is the hedge if the team wants a Chống lừa đảo / An ninh mạng-adjacent story.
- **Before coding,** spend 10 minutes in the MoMo app checking three things:
  1. Can Moni top up, transfer or book via chat?
  2. What does the GenAI CS bot do with "chuyển nhầm" or "nạp tiền bị trừ chưa nhận"?
  3. Can a Ví Phụ or any "ủy quyền" feature be driven by Moni?
  
  Any "yes" moves the corresponding idea down.

### Gaps
- No agent-wallet adoption data beyond Alipay AI Pay (100M users, 120M weekly transactions — [PYMNTS](https://www.pymnts.com/mobile/2026/alipay-ai-payment-health-apps-top-100-million-users/)) and one reporter test of the WeChat card ([Sina](https://finance.sina.com.cn/tech/roll/2026-06-17/doc-inictaev6080098.shtml)).
- No VN user-research evidence that people want to delegate errands to an AI. The only nearby figure is in the earlier research (Decision Lab, cited in `docs/KET_LUAN.md`): 21% trust GenAI at the final decision step. It argues for keeping per-debit confirm. I did not re-verify it here.
- Players not covered (see the section 2 Gaps): GCash/Maya, GoTo, PhonePe, Google Pay, Hello UPI, PayPay, Monzo, Chime, Alexa+, and OpenAI/Perplexity/Google checkout. A missed transplant could be hiding there.
