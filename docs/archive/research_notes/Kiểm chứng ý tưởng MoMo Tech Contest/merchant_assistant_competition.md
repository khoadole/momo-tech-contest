# Competition scan: "sales assistant" for small VN online sellers (chat→order, VietQR, auto-match, fake-bill defence, ledger/tax), as of 28/11/2026

Tag legend: [primary] = vendor/government page fetched and read; [secondary] = news article fetched and read; [snippet] = seen only in a search-result summary, not fetched (treat as weaker).
Method note: ~37 searches/fetches. Vendor marketing pages were read critically. Many claims are vendor self-reported.

## Q1. Transfer-to-order matching (Casso, SePay, payOS, Sapo, banks, MoMo, ZaloPay)

### Takeaway
Auto-confirming a bank transfer against an order by a code in the memo is a **solved, commoditised feature**. SePay, Casso/payOS and Sapo all do it, and payOS is free. Vendors deal with wrong memos **by removing the memo dependency**: a per-order virtual account (SePay VA) or a pre-filled QR (Sapo VietQR Pro). They do not fuzzy-match. A wrong memo means manual handling. I found **no product advertising fuzzy/AI matching of messy memos**. That is "not found", not "does not exist".

### Cited Findings
- **SePay** (sepay.vn) [primary]: "Tự động xác nhận thanh toán, đối soát giao dịch, xuất hóa đơn, phát loa". Webhooks to POS/websites. Integrations: WooCommerce, Haravan, Sapo, Shopify, HostBill, Google Sheets. Notifications via Telegram, Lark, mobile app, loa. The bank count conflicts on the same page (13+, 31 and 12 banks). Promos for individuals/HKD: VPBank "miễn phí 500 giao dịch mỗi tháng trong 1 năm" (26/06–31/12/2025). Does: memo-code auto-confirm + notifications. Doesn't: no fuzzy matching or ledger described. — [sepay.vn](https://sepay.vn/en)
- **SePay matching mechanics** [snippet]: it detects a configured payment-code prefix (max 5 chars live) inside the memo. — [SePay docs: cấu hình mã thanh toán](https://developer.sepay.vn/en/sepay-webhooks/cau-hinh-ma-thanh-toan); [Test mode](https://developer.sepay.vn/en/tien-ich-khac/test-mode/cau-hinh)
- **SePay "VA theo đơn hàng"** [snippet]: each order gets its own virtual account, so matching "không phụ thuộc nội dung chuyển khoản", and the bank app rejects a wrong amount. This directly solves the "messy memo" problem without AI. — [docs.sepay.vn/api-va-theo-don-hang](https://docs.sepay.vn/api-va-theo-don-hang.html); [sepay.vn VA by order](https://sepay.vn/en/tai-khoan-ao-theo-don-hang.html)
- **Casso developer docs** [snippet]: the webhook sends transactions; the integrator parses the order ID from the memo by prefix (e.g., "DH1231"→1231), with a case-sensitivity flag and order expiry (example: 3 days). A missing or wrong code is a parse failure left to the integrator. — [developer.casso.vn](https://developer.casso.vn/v1/thuc-hanh/tich-hop-xac-nhan-thanh-toan)
- **Casso** (casso.vn) [primary]: products are Casso Flow (incoming-money workflows, "đối soát chủ động và chính xác"), payOS (free gateway), Xinvoice (free e-invoice), Casso Xpense (beta), **Casso Table (beta): "AI làm báo cáo dòng tiền"**, and Casso Capital (loans up to 500tr). Customer count conflicts on the same page: "70K+ khách hàng" vs "1000+". "2M+ nghiệp vụ xử lý mỗi ngày". — [casso.vn](https://casso.vn)
- **payOS** (payos.vn, by Casso) [primary]: "Cổng thanh toán miễn phí" that uses the merchant's own bank account. Serves "cá nhân và doanh nghiệp" and says it needs no business licence, aimed at individual sellers, freelancers and MMO. Free BIDV-1K plan = "1.000 giao dịch / năm". Channels: website checkout, counter dynamic QR, social-media payment links. Soundbox offered in the BIDV promo. Does: free auto-confirm of VietQR payments to the seller's own account. Doesn't: no fuzzy matching described. — [payos.vn](https://payos.vn)
- **BIDV × Casso** [snippet]: BIDV virtual-account collection via Casso/payOS; promo of 12 months free for the first 100 new corporate customers (15/08–31/12/2024, expired). — [doanhnghiephoinhap.vn](https://doanhnghiephoinhap.vn/nhung-uu-dai-dac-biet-tu-su-ket-hop-bidv-casso-84550.html)
- **Sapo "VietQR Pro"** (updated 31/03/2025) [primary]: generates a per-order QR with recipient, amount and memo pre-filled, then "tự động cập nhật trạng thái 'đã thanh toán' cho đơn hàng". Multiple QRs per order are allowed. Requires a connected supported bank. The article frames the problem explicitly: when customers type the wrong memo, the system can't identify the payment and staff must process it manually [snippet of the same page]. — [sapo.vn VietQR Pro](https://www.sapo.vn/cap-nhat-tinh-nang/lay-ma-chuyen-khoan-VietQR-Pro)
- **Open-source/hobby tools** [snippet]: e.g., a "VPBank API auto payment" project that scans transaction history and matches orders by memo. This shows the technique is widely replicated. — [sourceforge vpbank-api-auto](https://sourceforge.net/projects/vpbank-api-auto/)
- **BIDV Open API** [snippet]: a bank-side automated reconciliation API for collection partners. — [BIDV devportal PDF](https://openapi.bidv.com.vn/devportal/sites/devportal.openapi.bidv.com.vn/files/2025-08/usecase_Đối%20soát%20thu%20hộ%20-%20chi%20hộ%20tự%20động.pdf)

### Inferences
- "Generate VietQR with an order-code memo + auto-confirm" adds no novelty on its own. payOS gives it away free, and SePay and Sapo have it built in.
- Industry practice handles the messy-memo case **upstream**: unique VA or locked pre-filled QR, plus dynamic QR with an exact amount. An AI fuzzy matcher competes with that design, so it should be pitched only for the residual case (customer types the account number manually, pays from another app, splits payment, or pays the wrong amount). Even then, matching by amount + time + sender name is a simple heuristic, not obviously "AI".

### Gaps
- Not checked individually: **VietQR.io**, **MB Biz / Techcombank Business / VPBank NEO Biz / ACB** (as matchers, not loa), **ZaloPay merchant**, and **MoMo's own order-code matching** for merchants (MoMo payment gateway / Đối tác MoMo).
- Not found: any explicit vendor statement about how unmatched transactions are queued or reviewed (SePay/payOS docs not read in full). Not found: any product advertising fuzzy/AI memo matching (queries tried: "SePay … nội dung chuyển khoản sai mã đơn", "Casso payOS giao dịch không khớp … xử lý thủ công").
- payOS/SePay paid-tier prices were not retrieved (pricing pages not fetched).

## Q2. Fake transfer screenshot defence (loa, bots, AI detection)

### Takeaway
The market's answer to "khách gửi ảnh chuyển khoản giả" is **real-time confirmation from the actual money feed**: payment speakers (loa), app push, and Telegram/Lark bots. This is mass-market and often free. MoMo alone has ~200K loa in the field, and MB, Techcombank and VPBank give speakers away. I found **no Vietnamese product that forensically detects edited transfer screenshots**. Only a Viblo technical article and US patents turned up.

### Cited Findings
- **MoMo Loa thông báo chuyển khoản** [primary]: reads out the amount within seconds; MoMo says it also announces transfers from other banks/e-wallets. Device cost "300.000 đồng", one-time payment [snippet of MoMo pages; one other MoMo page mentions a package "từ 70K/tháng". The conflict was not resolved]. — [momo.vn/loa-thong-bao-chuyen-khoan](https://www.momo.vn/loa-thong-bao-chuyen-khoan); [MoMo blog: loa về thẳng ngân hàng](https://www.momo.vn/blog/loa-bao-chuyen-khoan-momo-giup-nhan-tien-ve-thang-ngan-hang-c103dt2276)
- **MoMo loa linked to HKD bank account** from 19/03/2026 (press release 20/03/2026) [primary]. — [MoMo thông cáo 8587](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cap-nhat-moi-nhat-ve-giai-phap-nhan-tien-8587)
- **MoMo loa scale** [snippet]: "gần 200.000 chủ quán và tiểu thương" use MoMo's loa (Đại biểu Nhân dân, ~20/03/2026); "hơn 200.000 điểm bán vừa và nhỏ" (MoMo release 11/06/2026, via search summary). — [daibieunhandan.vn](https://daibieunhandan.vn/mua-cao-diem-ban-hang-loa-thong-bao-chuyen-khoan-tro-thanh-tro-thu-dac-luc-cua-tieu-thuong-10410575.html); [MoMo: loa tiêu chuẩn](https://www.momo.vn/tin-tuc/thong-bao/loa-thong-bao-chuyen-khoan-momo-tieu-chuan-8832)
- **MB loa** [snippet]: a Mibrand survey puts MB at 39% share of HKD/tiểu thương loa users vs Techcombank 23%. MB gives the device free; service + amount readout "từ 39.000đ/tháng". — [vneconomy: MB Top 1 loa](https://vneconomy.vn/mb-la-thuong-hieu-top-1-duoc-ho-kinh-doanh-lua-chon-dang-ky-va-su-dung-giai-phap-loa-thanh-toan.htm); [brandsvietnam](https://www.brandsvietnam.com/congdong/topic/mbbank-dan-dau-thi-phan-ve-loa-thanh-toan-danh-cho-tieu-thuong)
- **Techcombank Soundbox** [snippet]: free device, no deposit or monthly fee for customers with primary transactions at TCB; the device is recalled if monthly transaction volume is low. — [techcombank.com Soundbox](https://techcombank.com/ho-kinh-doanh-va-doanh-nghiep-nho/ho-kinh-doanh/quan-ly-doanh-thu/soundbox); [biểu phí PDF](https://techcombank.com/content/dam/techcombank/public-site/documents/bieu-phi-dich-vu-soundbox.pdf)
- **VPBank** [snippet]: a giveaway of 50,000 speakers to HKD switching from other banks' loa, via the "Shop Thịnh Vượng Pro" app. — [vpbank.com.vn](https://www.vpbank.com.vn/i/thu-cu-tang-moi-len-doi-kinh-doanh)
- **ZaloPay loa** [snippet, from a MoMo competitor blog]: standalone and terminal-integrated speakers exist. — [MoMo blog top 5 loa](https://www.momo.vn/blog/top-5-loa-thong-bao-chuyen-khoan-tot-nhat-hien-nay-c103dt1752)
- **Bots/notifications** [snippet]: SePay offers Telegram/Lark bank-transaction notifications plus a free app. Techcombank offers balance alerts via Zalo (paid: 15,000đ for 1–50 msgs/month; cheaper tier from 04/09/2025). Shinhan offers Zalo + SMS fallback. BIDV offers free OTT alerts in SmartBanking. — [SePay App Store](https://apps.apple.com/app/sepay/id6523435118); [Techcombank Zalo alerts](https://techcombank.com/thong-tin/thong-bao/thong-bao-dich-vu-tin-nhan-bien-dong-so-du-tai-khoan-thanh-toan-qua-zalo); [BIDV 0 đồng](https://nhadautu.vn/nhan-bien-dong-so-du-voi-muc-phi-0-dong-tai-bidv-d80832.html)
- **MoMo merchant anti-fraud** (31/12/2025) [primary]: MoMo's AI monitors unusual merchant transactions and may temporarily hold suspicious revenue. This concerns fraud *by* merchants and abnormal flows; the page says nothing about fake screenshots. — [MoMo 8332](https://www.momo.vn/tin-tuc/thong-bao/momo-dong-hanh-cung-quy-cua-hang-tang-cuong-bao-8332)
- **MoMo × Bộ Công an AI anti-fraud** (09/07/2026) [primary]: real-time risk scoring, "khoảng 29.000 giao dịch bất thường mỗi ngày", FlashMark+eKYC anti-deepfake, graph analysis, cooperation with A05. The page doesn't mention fake bills or offer merchant-facing tools. — [MoMo 8893](https://www.momo.vn/tin-tuc/thong-bao/momo-va-bo-cong-an-dong-hop-tac-day-lui-lua-dao-8893)
- **Screenshot forensics** [snippet]: only a Viblo technical article (ELA, font consistency vs bank-app fonts) and US patents. No VN product was found. — [viblo.asia](https://viblo.asia/p/ai-phat-hien-gian-lan-va-sai-lech-hoa-don-tu-dong-AWVpXj9PV05)
- **Receipt verification by banks** [snippet]: no public tool to validate a receipt. Banks advise checking your own app history / FT reference code and calling the hotline; MB warns of fake receipts and invalid transaction codes. — [quantrimang MB tra cứu](https://quantrimang.com/cong-nghe/huong-dan-tra-cuu-ma-giao-dich-tren-mb-bank-202037); [VPBank tra cứu mã giao dịch](https://www.vpbank.com.vn/bi-kip-va-chia-se/retail-story-and-tips/account/tra-cuu-ma-giao-dich)

### Inferences
- Wherever a seller has a loa, a bank push or an auto-confirm feed, a fake screenshot is defeated by "did the money arrive?", which police and MoMo both recommend. Screenshot forensics is therefore **redundant where auto-confirmation exists**. It adds value only for sellers who rely on screenshots (no loa, or a busy seller reconciling many chats), or as a UX nudge: "this chat claims 'đã chuyển' but no matching credit arrived within N minutes".
- MoMo judges will know MoMo already sells ~200K loa and positions it as the answer to "kiểm soát nhận tiền".

### Gaps
- Not found: any VN app/vendor offering AI detection of edited transfer screenshots (queries: "phát hiện bill chuyển khoản giả AI…", "tra cứu xác thực biên lai…"). This is evidence of absence from 2 searches, not proof.
- Not checked: VietinBank, TPBank and Casso-branded loa; Zalo bot integrations from SePay/Casso.

## Q3. Prevalence of fake transfer screenshots against sellers (2024–2026)

### Takeaway
It is a real, recurring, police-warned scam in 2025–2026, with arrests and prosecutions. I found **no national statistic** isolating fake-bill fraud against sellers. The only national number is total online fraud loss in 2025.

### Cited Findings
- Hưng Yên, Feb 2026 [secondary]: a suspect (born 2005) showed fake transfer images/receipts to a trader at Sông Hồng agricultural market, received **100 million VND** cash, and was arrested 25/02/2026. Police advised "trực tiếp kiểm tra, xác nhận tiền đã vào tài khoản trước khi giao tiền hoặc hàng hóa". — [Tuổi Trẻ 25/02/2026](https://tuoitre.vn/dung-hinh-anh-chuyen-khoan-gia-chiem-doat-100-trieu-cua-nguoi-ban-hang-20260225220126434.htm)
- Cần Thơ [snippet]: police prosecuted a person who used online tools to create fake transaction images for sellers. Hà Tĩnh [snippet]: a fake "deposit" screenshot was used to pressure an online seller to ship. — [CafeF warning](https://cafef.vn/cong-an-canh-bao-khan-den-nguoi-dan-ho-kinh-doanh-thuc-hien-giao-dich-chuyen-khoan-sau-day-188260803094554198.chn); [hatinh.gov.vn](https://hatinh.gov.vn/vi/bai-viet/can-than-sap-bay-lua-dao-khi-chot-don-mua-hang-cong-khai-tren-mang-xa-hoi); [Báo Hà Tĩnh: bill "fake"](https://baohatinh.vn/canh-giac-voi-hoa-don-chuyen-khoan-fake-post258922.html); [Báo Hà Tĩnh: hình ảnh chuyển tiền giả](https://baohatinh.vn/canh-giac-voi-thu-doan-lua-dao-bang-hinh-anh-chuyen-tien-gia-qua-thanh-toan-tai-khoan-ngan-hang-o-ha-tinh-post238165.html)
- Bộ Công an [snippet]: warns online sellers about fake Western Union bills. — [baomoi](https://baomoi.com/bo-cong-an-canh-bao-thu-doan-lua-dao-gioi-kinh-doanh-online-c35277047.epi)
- Cục An toàn thông tin via Tạp chí Công Thương [snippet]: don't ship until money shows in the account, even if a screenshot was sent. — [tapchicongthuong](https://tapchicongthuong.vn/nhan-dien-lua-dao-gia-mao-bien-lai-chuyen-tien-thanh-cong-116612.htm)
- National context [primary, MoMo citing Bộ Công an]: **over 8,000 billion VND** lost to online fraud in 2025 (all types). — [MoMo 8893](https://www.momo.vn/tin-tuc/thong-bao/momo-va-bo-cong-an-dong-hop-tac-day-lui-lua-dao-8893)
- Other coverage [snippet]: [lsvn.vn](https://lsvn.vn/canh-bao-thu-doan-moi-nham-lua-dao-chiem-doat-tai-san-cua-nguoi-ban-hang-online-a48646.html); [thegioididong](https://www.thegioididong.com/tin-tuc/canh-bao-no-ro-chieu-tro-gia-mao-hoa-don-chuyen-tien-1523452)

### Inferences
- The pain is real and newsworthy, which supports problem validity, but the official recommended fix is the one loa/auto-confirm already provides.

### Gaps
- No count of fake-bill cases or losses specific to sellers was found for 2024–2026.

## Q4. Chat-to-order with AI (Pancake/Botcake, Sapo, MISA AVA, KiotViet, others)

### Takeaway
**This space is already occupied by the biggest VN SME vendors.** MISA (AVA Bán hàng, rolled out widely 17/11/2026 [snippet]) claims its AI agent creates and manages orders inside the conversation and syncs them to MISA eShop/CRM. Sapo has created orders from FB/Zalo/Zalo OA/Instagram chats since 09/2025, with AI address suggestion and a chatbot that merges multi-product orders. Botcake (Pancake) runs GPT-based in-chat carts and checkout links across 8 channels. What is still thin: products that **paste a personal-Zalo chat** (not a connected OA/fanpage) and extract a full order, and that close the loop to payment matching.

### Cited Findings
- **MISA AVA Bán hàng** [primary]: the agent "tạo và quản lý đơn hàng, lịch hẹn xuyên suốt trong hội thoại", "Tự động ghi nhận thông tin", auto-syncs orders and customers to MISA eShop and AMIS CRM with no re-entry, integrates COD + QR payment, runs on Facebook, Instagram, Zalo and website, and is listed under "Hộ kinh doanh". No price shown (free trial). — [amis.misa.vn AVA Bán hàng](https://amis.misa.vn/agentwork/misa-ava-ban-hang/)
- MISA AVA wide launch date "17/11/2026", for "doanh nghiệp, hộ kinh doanh và cá nhân kinh doanh"; MISA Agent Sales "tạo đơn hàng trực tiếp từ hội thoại" and applies price/promotion policies [snippet]. — [MISA announcement](https://amis.misa.vn/?p=302661); [Thêm đơn hàng bằng AI trên AMIS CRM](https://amis.misa.vn/?p=274495)
- **Sapo Chat OmniAI** [snippet]: since the 09/2025 update, sellers can create Facebook, Zalo, Zalo OA and Instagram orders inside the chat app. Name, address, source and tags auto-transfer to the order. Sapo claims AI address suggestion "chính xác tới 90%". Chatbot AI integrated with Zalo, Zalo OA and Instagram for "tư vấn, tự động chốt đơn". Sapo claims "+230,000 nhà bán hàng". — [Sapo: tạo đơn trên Chat OmniAI](https://www.sapo.vn/cap-nhat-tinh-nang/tao-don-tren-app-chat-omniai); [đồng bộ thông tin](https://www.sapo.vn/cap-nhat-tinh-nang/tao-don-tren-app-chat-omnai); [Chatbot AI Zalo](https://www.sapo.vn/cap-nhat-tinh-nang/tich-hop-instagram-zalo-zalo-oa-vao-chatbot-ai); [sapo là gì](https://sapo.vn/sapo-la-gi.html)
- **Sapo OmniAI page** [primary]: chatbot AI replies on fanpages, "chốt đơn theo từ khóa" for posts/video/livestream, 24/7 AI order closing, Shopee/TikTok Shop connected, VietQR/VNPAY QR/ZaloPay integrated. No price shown. — [sapo.vn/omniai](https://www.sapo.vn/omniai.html)
- **Sapo Chatbot AI upgrade** (10/06/2025) [primary]: identifies each product a customer mentions, merges them into one order, confirms products and quantities with the customer, then staff create the order or send a payment link. Image-based product search. Human-in-loop; address/phone extraction not mentioned. — [Sapo nâng cấp chatbot AI](https://www.sapo.vn/cap-nhat-tinh-nang/nang-cap-chatbot-ai)
- **Botcake (Pancake)** [primary]: "Recommends relevant products, builds a smart cart, and sends checkout links — all within chat". Hands off to staff when needed. Channels: Messenger, Instagram, WhatsApp, Zalo, TikTok, LINE, Telegram, Viber. "Free to start"; the business pays OpenAI for GPT. It doesn't state that it collects name/phone/address or pushes to Pancake POS. — [botcake.io AI agent](https://botcake.io/features/botcake-ai-agent)
- **Pancake POS** [snippet]: multi-channel (FB, IG, Zalo, TikTok, WhatsApp, Line, Shopee, Lazada, Woo), "hơn 80,000 cửa hàng" active, leads auto-created. — [Pancake POS App Store](https://apps.apple.com/app/id6443717170)
- **KiotViet** [snippet, from a Sapo comparison]: multi-channel chat with Zalo OA + personal Zalo. No evidence found of AI chat-to-order. — [Sapo blog phần mềm bán hàng Zalo](https://www.sapo.vn/blog/phan-mem-ban-hang-zalo)

### Inferences
- "LLM turns a chat into an order" is **not novel** in VN in late 2026. MISA and Sapo, both with HKD-targeted products, already market it, and Botcake ships GPT agents.
- Possible remaining angle: a zero-integration flow (seller **pastes or forwards** a personal Zalo/FB chat, no OA or fanpage connection needed). Incumbents depend on connected channels, and personal Zalo is API-restricted. This is a UX/positioning gap, not a technology gap, and Sapo already lists personal Zalo among its channels [snippet].

### Gaps
- Not checked individually: **Haravan / Harasocial, Nhanh.vn, Fchat, Bizfly, Zalo OA / Zalo Mini App native tools, Shopee / TikTok Shop seller AI tools, KiotViet AI**.
- Prices for MISA AVA, Sapo OmniAI and Botcake paid tiers were not retrieved.

## Q5. Tax/bookkeeping for hộ kinh doanh after thuế khoán ended (1/1/2026)

### Takeaway
Thuế khoán was abolished from 1/1/2026; HKD now self-declare on actual revenue. The 24/4/2026 tax-law amendment dropped the fixed 500-million figure and delegated the threshold to the Government. **Nghị định 141/2026/NĐ-CP (29/4/2026) set it at 1 billion VND/year**: at or below that, no VAT and no PIT. Sources conflict on whether it applies from 1/1/2026 or 29/4/2026. Sapo Tax (auto-ledger per TT152), Sapo's auto 01/CNKD form, KiotViet's free tax/accounting module, MISA's HKD bundle and the eTax Mobile chatbot already address HKD bookkeeping and declaration. MoMo has said only that pre-filled tax forms are *planned*.

### Cited Findings
- Thuế khoán abolished from 1/1/2026; self-declare/self-pay on actual revenue [primary for the abolition statement]. — [cafeland 24/04/2026](https://cafeland.vn/tin-tuc/chinh-thuc-bo-nguong-chiu-thue-500-trieu-dongnam-voi-ho-kinh-doanh-150910.html); [VOH](https://voh.com.vn/kinh-te/tu-112026-chinh-thuc-bo-thue-khoan-chuyen-sang-ke-khai-thue-642709.html)
- On 24/4/2026 the National Assembly (466/488 votes) passed the law amending PIT, VAT, CIT and SCT. The PIT provision exempts individuals with revenue at or below a Government-set level, so "ngưỡng chịu thuế 500 triệu đồng… sẽ chính thức bãi bỏ" [secondary]. Law number and effective date are not given on the page. — [cafeland](https://cafeland.vn/tin-tuc/chinh-thuc-bo-nguong-chiu-thue-500-trieu-dongnam-voi-ho-kinh-doanh-150910.html)
- Nghị định 68/2026/NĐ-CP (05/3/2026) originally set 500 million [snippet]. — [luatvietnam](https://luatvietnam.vn/thue-phi-le-phi/bo-nguong-doanh-thu-mien-thue-500-trieu-dong-nam-cua-ho-kinh-doanh-trong-luat-565-108491-article.html); [luatminhkhue](https://luatminhkhue.vn/lich-nop-to-khai-thue-cac-thang-dau-nam-2026-theo-nghi-dinh-68.aspx)
- **Nghị định 141/2026/NĐ-CP (29/4/2026)** replaces "500 triệu" with "1 tỷ đồng" across Arts. 3, 4, 8, 9–12, 17 and 18 of ND 68. MISA's page (01/07/2026) says it is effective from 01/01/2026. HĐĐT is mandatory above 1 tỷ and voluntary at or below; if cumulative revenue reaches 1 tỷ, the HKD must register HĐĐT within 30 days [secondary/vendor]. — [misaeshop.vn](https://www.misaeshop.vn/?p=40801); [tapchicongthuong: áp dụng từ 1/1/2026](https://tapchicongthuong.vn/chinh-thuc--nang-nguong-chiu-thue-voi-ho-kinh-doanh-len-1-ty-dong-nam--ap-dung-tu-1-1-2026-514336.htm) [snippet]; [baodautu](https://baodautu.vn/chinh-thuc-ban-hanh-nghi-dinh-nang-nguong-chiu-thue-voi-ho-kinh-doanh-len-1-ty-dongnam-d581336.html) [snippet]. **Conflict**: another source says the exemption applies from 29/4/2026 [snippet]. — [thuvienphapluat](https://thuvienphapluat.vn/phap-luat-nha-dat/doanh-thu-dong-thue-ho-kinh-doanh-nam-2026-theo-quy-dinh-moi-nhat-la-bao-nhieu-17008.html)
- Consolidated text: VBHN 25/2026/VBHN-NĐ-BTC (13/8/2026) [snippet]. A **3 tỷ** threshold appears only as an unconfirmed draft [snippet]. — [thuvienphapluat 3 tỷ thực hư](https://thuvienphapluat.vn/hoi-dap-phap-luat/nang-nguong-doanh-thu-mien-thue-hkd-len-3-ty-dongnam-thuc-hu-ra-sao-138087752.html)
- Ministry of Finance estimate (at the earlier threshold): ~2.3 million HKD (~90%) would pay no tax [snippet]. Another headline: raising to 1 tỷ adds ~255K more exempt HKD [snippet]. — [24hmoney](https://24hmoney.vn/news/bo-thue-khoan-ho-kinh-doanh-tinh-thue-the-nao-tu-2026-c26a2700713.html); [nongnghiepmoitruong](https://nongnghiepmoitruong.vn/nang-nguong-chiu-thue-len-1-ty-dong-nam-255-trieu-ho-kinh-doanh-vo-oa-d809014.html)
- Forms [snippet, Sapo]: 01/TKN-CNKD for revenue at or below 1 tỷ, 01/CNKD for revenue above 1 tỷ. TT 18/2026/TT-BTC is amended by TT 50/2026 (13/5/2026). Q3/2026 deadline was moved to 02/11/2026 under ND 252/2026. — [Sapo 01/TKN-CNKD](https://www.sapo.vn/blog/huong-dan-dien-to-khai-01-tkn-cnkd); [einvoice Q3/2026](https://einvoice.vn/tin-tuc/ke-khai-thue-quy-iii-2026-online)
- **Sapo Tax** (updated 27/01/2026) [primary]: auto-pulls sales orders and e-invoices, groups revenue into tax categories, fills HKD ledgers (S1a-HKD, S2a-HKD per TT 152/2025/TT-BTC), and feeds a declaration. The page still uses the pre-ND141 500tr boundary for S1a. Submission to the tax authority is not stated. — [Sapo Tax](https://www.sapo.vn/cap-nhat-tinh-nang/ra-mat-sapo-tax)
- **Sapo auto-generate 01/CNKD** on Sapo Invoice, registration opened 10/07/2025 [snippet]. — [Sapo 01/CNKD](https://www.sapo.vn/cap-nhat-tinh-nang/tu-dong-lap-to-khai-01-CNKD)
- **KiotViet** free tax & accounting module for HKD (26/09/2025) [snippet]. — [VCCI](https://vcci.com.vn/tin-tuc/kiotviet-mien-phi-phan-mem-ke-toan-cho-ho-kinh-doanh)
- **MISA eShop** "Bộ giải pháp Hộ kinh doanh: Bán hàng – Hóa đơn – Khai thuế" plus a "Công cụ tính thuế HKD" [primary; functions not detailed]. — [misaeshop.vn](https://www.misaeshop.vn/?p=40801)
- **eTax Mobile**: HKD can declare and pay via the app; a virtual-assistant chatbot guides declaration; 10.7M+ installs by mid-May 2026 [snippet]. — [einvoice: trợ lý ảo eTax](https://einvoice.vn/tin-tuc/hkd-ke-khai-thue-nop-thue-tro-ly-ao-etax-mobile); [Đại biểu Nhân dân: chatbot AI kê khai](https://daibieunhandan.vn/chatbot-ai-ho-tro-ho-kinh-doanh-ke-khai-thue-dien-tu-10431963.html)
- **MoMo** (20/03/2026) [primary]: plans ("dự kiến") to let partners align their account name with the business registration (GPKD) and download pre-filled tax declaration forms. — [MoMo 8587](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cap-nhat-moi-nhat-ve-giai-phap-nhan-tien-8587)

### Inferences
- With a 1 tỷ/year threshold, most small FB/Zalo sellers owe **zero** VAT/PIT. A "tax estimate" mostly becomes a **threshold tracker** ("you're at 780tr; at 1 tỷ you need HĐĐT and pay tax") plus ledger/form export. Sapo Tax and KiotViet already target this, and MoMo has announced it on its roadmap.
- MoMo-staff judges are likely aware of MoMo's own planned tax-form feature.

### Gaps
- Sector tax rates and the calculation method above the threshold were **not verified in this session** (no source fetched states them). Do not cite rates from memory.
- Exact law number of the 24/4/2026 amendment and the authoritative effective date of ND 141 were not confirmed from the official gazette.
- Whether KiotViet or MISA auto-file to the tax authority was not verified.

## Q6. MoMo's merchant offering for small sellers

### Takeaway
MoMo already serves this exact segment with Tài khoản Đối tác MoMo / app Đối tác MoMo, QR Doanh nghiệp, loa (~200K), a revenue view, the Moni AI Q&A for HKD questions, AI transaction monitoring, and a planned tax-form feature. I found **no MoMo "sổ bán hàng"/order ledger, chat-to-order, or AI logo/promo designer for merchants**.

### Cited Findings
- Tài khoản Đối tác MoMo with **QR Doanh nghiệp** (receiving account in the HKD's name, tied to GPKD) and **Loa báo chuyển khoản**. Loa links to the HKD bank account from 19/03/2026. Cites TT 25/2025/TT-NHNN, ND 68/2026, TT 18/2026. Pre-filled tax forms are "dự kiến". No ledger, revenue or AI features described [primary]. — [MoMo 8587](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cap-nhat-moi-nhat-ve-giai-phap-nhan-tien-8587)
- "Hơn 500.000 tiểu thương" use QR MoMo (date unclear) [snippet]; ~200K loa (Q2 above). The MM Mega Market partnership *targets* 1 million tiểu thương (a goal, not achieved) [snippet]. — [daibieunhandan](https://daibieunhandan.vn/mua-cao-diem-ban-hang-loa-thong-bao-chuyen-khoan-tro-thanh-tro-thu-dac-luc-cua-tieu-thuong-10410575.html); [MoMo × MM Mega Market](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-mm-mega-market-cong-bo-hop-tac-chien-luoc-mo-8011)
- **Moni AI** [snippet]: shop owners can chat with "Moni - trợ thủ AI" about HKD questions (Q&A only). Revenue and transaction checks happen in the Đối tác MoMo mini app or website. — [MoMo: loa đúng chuẩn tài khoản HKD](https://www.momo.vn/tin-tuc/khuyen-mai/loa-bao-momo-nhan-tien-dung-chuan-tai-khoan-ho-8565); [momo.vn/dtdn](https://www.momo.vn/dtdn)
- MoMo "bộ giải pháp" for tiểu thương covering payment, operations and credit [snippet, not fetched]. — [MoMo 7891](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/bo-giai-phap-tai-chinh-tu-momo-giup-tieu-thuong-7891)
- MoMo merchant AI monitoring and temporary holds (31/12/2025) [primary]. — [MoMo 8332](https://www.momo.vn/tin-tuc/thong-bao/momo-dong-hanh-cung-quy-cua-hang-tang-cuong-bao-8332)
- Merchant MoMo app exists on the App Store [snippet]. — [apps.apple.com Merchant MoMo](https://apps.apple.com/us/app/-/id1486634749)

### Inferences
- A pitch to MoMo judges for "loa + QR + revenue view" would read as copying MoMo. The defensible framing is an **order layer on top of MoMo's existing payment rails**: chat→order→MoMo QR→auto-match→ledger/threshold. MoMo currently shows payments, not orders.

### Gaps
- Total MoMo merchant count for 2026 was not found.
- Not found: MoMo "sổ bán hàng" or an AI logo/promo designer for merchants (1 search). Not verified whether the Đối tác MoMo app has order or memo matching.

## What is genuinely not covered (based on the evidence above; "not found" ≠ "does not exist")

1. **Fuzzy/AI matching of messy memos to open orders**: no vendor found advertising it (Q1). The incumbents' design sidesteps it with VA-per-order and pre-filled QR, and a wrong memo falls back to manual handling (Sapo). The gap is narrow: only the residual of manually typed transfers.
2. **Forensic detection of edited transfer screenshots**: no VN product found (Q2). It is low value wherever loa or auto-confirm exists, which is the official advice.
3. **"Đã chuyển" claim vs actual-credit cross-check inside the chat**: no product found that reads a chat, sees "đã chuyển khoản rồi nha", and flags that no matching credit arrived. This is plausibly novel as a *combination*, though each piece exists.
4. **Paste-a-chat (no channel integration) order extraction for personal-Zalo sellers**: incumbents (MISA AVA, Sapo OmniAI, Botcake) require connected channels. This is a positioning/UX gap, not a tech gap, and personal Zalo is listed by Sapo [snippet].
5. **End-to-end loop on MoMo rails** (chat→order→MoMo QR with code→auto-match→threshold ledger) for micro-sellers: covered piecemeal by Sapo (VietQR Pro + OmniAI + Tax), MISA (AVA + eShop + tax), SePay/payOS and MoMo (loa/QR, planned tax forms). Only the MoMo-native integration is open.
6. **Already covered, do not claim as novel**: VietQR with an order-code memo; auto-confirm by memo; loa and Telegram notifications; AI chat-to-order; HKD ledger (S1a/S2a) and declaration forms; HKD tax Q&A chatbots (eTax, Moni).

Products not checked at all (state as unverified): VietQR.io, MB Biz, Techcombank Business, VPBank NEO Biz, ACB merchant apps (as matchers), ZaloPay merchant, Haravan/Harasocial, Nhanh.vn, Fchat, Bizfly, Zalo OA/Mini App native tools, Shopee/TikTok Shop seller AI, KiotViet AI chat.
