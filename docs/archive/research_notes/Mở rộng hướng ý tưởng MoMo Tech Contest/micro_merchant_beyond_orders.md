# Micro-merchant product directions beyond order management and payment matching (as of 28/11/2026)

Research date: 28/11/2026. About 38 searches and fetches.

Labels used in this file:
- **[primary]**: the organisation's own page or official text.
- **[secondary]**: a press report or vendor blog. Every [secondary] item was fetched and read.
- **[snippet]**: seen only in a search-result summary, not opened. Re-check before quoting.

The prior note `../Kiểm chứng ý tưởng MoMo Tech Contest/merchant_assistant_competition.md` (Q5) already covers Sapo Tax, the KiotViet tax module, the MISA bundle, eTax Mobile, MoMo's planned pre-filled forms and the Moni assistant. This file does not repeat that material. It adds what is new.

---

## 1. What compliance burden actually lands on the smallest household businesses after 1/1/2026? (NĐ 141/2026 verification)

### Takeaway
NĐ 141/2026 raised the no-tax revenue threshold to **1 tỷ đồng/năm**. Several concordant secondary sources say so, but I could not open the official text: thuvienphapluat returned HTTP 403. Households at or below 1 tỷ owe no VAT and no PIT, and e-invoices are optional for them. What remains is light:
- notify revenue on 01/TKN-CNKD (frequency in 2026 is contested; see the findings below);
- declare their business bank and e-wallet accounts;
- keep vouchers and revenue records.

The heavy burden sits **above 1 tỷ**: cash-register e-invoices, quarterly returns, the choice of tax method, and documenting input costs. POS vendors already compete in that segment. So for street vendors, a "tax assistant" has lost most of the pain it would have relieved.

### Cited Findings
- NĐ 141/2026/NĐ-CP was issued **29/04/2026**, effective **01/01/2026**. Revenue ≤1 tỷ/năm means no VAT and no PIT. E-invoices (tax-coded or cash-register) are mandatory above 1 tỷ and optional at or below. A household whose cumulative revenue passes 1 tỷ must register for e-invoices within 30 days after the end of that tax period. Above 1 tỷ, returns are quarterly. Tax already paid at ≤1 tỷ, including tax withheld by platforms, is refunded or offset. [secondary, vendor] — [Sapo blog NĐ 141](https://www.sapo.vn/blog/nghi-dinh-141-2026-nd-cp)
- **Revenue-notification frequency: conflicting sources.**
  - einvoice.vn: households at or below 1 tỷ notify actual revenue **once a year, by 31/01 of the following year**, on 01/TKN-CNKD. Basis: Điều 8.1.a NĐ 68/2026 as amended by NĐ 141, and Điều 4 TT 18/2026. This also applies to new households, and the VAT/PIT exemption does not exempt them from notifying. [secondary, vendor; date not captured] — [einvoice.vn](https://einvoice.vn/tin-tuc/hkd-doanh-thu-duoi-1-ty-nam)
  - Sapo's NĐ 141 page gives **twice** (by 31/7 and by 31/1) for households that *start* in the first half-year [secondary] — [Sapo](https://www.sapo.vn/blog/nghi-dinh-141-2026-nd-cp).
  - A search summary said households at or below 500tr file twice in 2026 (31/7/2026 and 31/1/2027). It likely predates NĐ 141 [snippet, source page unconfirmed]. "Thông báo doanh thu 6 tháng đầu năm trên eTax Mobile Mẫu 01/TKN-CNKD" [snippet] — [thuvienphapluat](https://thuvienphapluat.vn/hoi-dap-phap-luat/cach-hkd-thong-bao-doanh-thu-6-thang-dau-nam-tren-etax-mobile-mau-01tkncnkd-ra-sao-138098414.html)
- Concordant reports [snippet]: [SGGP](https://www.sggp.org.vn/nang-nguong-chiu-thue-voi-ho-kinh-doanh-len-1-ty-dongnam-post850439.html), [Tạp chí Công Thương "áp dụng từ 1/1/2026"](https://tapchicongthuong.vn/chinh-thuc--nang-nguong-chiu-thue-voi-ho-kinh-doanh-len-1-ty-dong-nam--ap-dung-tu-1-1-2026-514336.htm), [PLO, refund of tax paid](https://plo.vn/chinh-thuc-nang-nguong-doanh-thu-chiu-thue-voi-ca-nhan-ho-kinh-doanh-len-1-ti-dongnam-post906478.html), [Lao Động EN](https://news.laodong.vn/kinh-doanh/nghi-dinh-1412026nd-cp-nang-nguong-chiu-thue-len-1-ti-dong-cho-ho-kinh-doanh-1693886.ldo). The earlier note records one snippet claiming the threshold applies only from 29/04/2026, so the effective date is not fully settled.
- Households at or below 1 tỷ that do not use e-invoices must still "lưu giữ chứng từ, ghi chép doanh thu". Revenue is the household's total across all locations, so three shops at about 400tr each (1.2 tỷ) are taxable. Officials acknowledged that some households "ghìm doanh thu" (hold revenue down) to stay under 1 tỷ. A Hà Nội pilot found that 42% of households owed no tax against a predicted 90%. **That pilot used the old 500tr threshold, so it is not a measure of the share under 1 tỷ.** Roundtable held 26/05/2026. [secondary] — [Nhân Dân 26/05/2026](https://nhandan.vn/ocop/nguong-1-ty-dong-va-cu-hich-thay-doi-cach-quan-ly-ho-kinh-doanh-post964740.html)
- All households must declare their business bank and e-wallet accounts to the tax authority. The deadline for households under 1 tỷ was 31/7/2026, under TT 18/2026, amended by TT 50/2026. [snippet; search summary attributes it to Techcombank, source page unconfirmed] — candidates: [Techcombank khai báo tài khoản](https://techcombank.com/thong-tin/blog/khai-bao-tai-khoan-ngan-hang-voi-co-quan-thue), [Techcombank liên kết eTax](https://techcombank.com/thong-tin/blog/lien-ket-tai-khoan-ngan-hang-voi-etax-mobile). 95% of households had notified accounts by mid-2026 [secondary] — [VCCI 14/07/2026](https://vcci.com.vn/tin-tuc/cuc-thue-se-ho-tro-ho-kinh-doanh-ke-khai-dung-xu-ly-che-giau-doanh-thu)
- From 01/03/2026 a household's account must carry the name on its business registration. [snippet; attributed to MISA eShop, source page unconfirmed] — candidate: [misaeshop.vn/?p=49319](https://www.misaeshop.vn/?p=49319). **Possibly contested**: a Luật Minh Khuê result titled "Khung pháp lý và tính xác thực của lộ trình bắt buộc tài khoản chính chủ" questions whether this rule is real [snippet] — [Luật Minh Khuê](https://luatminhkhue.vn/bat-buoc-dung-tai-khoan-ngan-hang-chinh-chu-cho-ho-kinh-doanh-tu-1-3-2026.aspx)
- PIT rates on the income method are 15%, 17% and 20% under Luật TNCN 109/2025. Above 3 tỷ the income method (revenue − cost) × rate is mandatory; between the lower bound and 3 tỷ the household may choose. [snippet; search summary, exact source page unconfirmed] — candidates: [VnEconomy](https://vneconomy.vn/ho-kinh-doanh-chon-tinh-thue-theo-thu-nhap-phai-ap-dung-toi-thieu-2-nam-lien-tiep.htm), [Sapo NĐ 68](https://www.sapo.vn/blog/nghi-dinh-68-ve-quan-ly-thue-doi-voi-ho-ca-nhan-kinh-doanh). Choosing the income method locks it in for at least 2 consecutive years [snippet, headline only]. Households are "lúng túng chọn phương pháp tính thuế khi doanh thu thay đổi" [snippet, headline] — [VnEconomy](https://vneconomy.vn/ho-kinh-doanh-lung-tung-chon-phuong-phap-tinh-thue-khi-doanh-thu-thay-doi.htm)
- Sector example from before NĐ 141: grocery at 1% VAT + 0.5% PIT, food service at 3% VAT + 1.5% PIT. [secondary, 20/11/2025] — [VnEconomy](https://vneconomy.vn/chuyen-gia-khuyen-nghi-ho-kinh-doanh-tach-bach-dong-tien-de-giam-ganh-nang-giai-trinh.htm)
- Above 1 tỷ, e-invoices are mandatory across all sales channels from 1/7/2026 under NĐ 254/2026. [snippet] — [Báo Pháp luật: áp dụng HĐĐT từ 1/7/2026](https://doanhnhan.baophapluat.vn/ap-dung-hoa-don-dien-tu-voi-ho-kinh-doanh-tu-ngay-1-7-2026-phan-dinh-ro-truong-hop-bat-buoc-va-mien-tru.html)
- Households in difficult areas get 12 months of free e-invoice service under NĐ 141 and NĐ 254. [snippet] — [VOV](https://vov.vn/kinh-te/ho-kinh-doanh-lo-chi-phi-hoa-don-dien-tu-bo-tai-chinh-len-tieng-post1322965.vov)

### Inferences
- For a phở stall or market vendor at or below 1 tỷ, the real obligations are three: (1) know your cumulative revenue across **all** channels and locations; (2) file 01/TKN-CNKD (once a year by 31/1 per einvoice.vn, with a possible extra H1-2026 filing in the transition year); (3) be able to show that money arriving in a declared account and not counted as revenue really is non-revenue. A deterministic engine can encode all three. None of them needs tax-rate advice.
- The genuinely hard decisions (lump-sum-style revenue % versus income method, input-cost evidence) only matter above 1 tỷ. That is a smaller and more professional segment, and Sapo, KiotViet, MISA and the banks are already selling to it.

### Gaps
- Official NĐ 141 text not read (403). The effective date (1/1 vs 29/4/2026) is slightly contested.
- Notification frequency for households at or below 1 tỷ (once by 31/1, versus twice in 2026 or for new households) is unresolved. The rules engine must version this by year and household start date.
- Not verified whether the 15% bracket now starts at 500tr or at 1 tỷ after NĐ 141.
- No official count of households at or below 1 tỷ. An earlier note cites a MoF estimate of about 2.3M households (about 90%) exempt at the old threshold, plus about 255K more at 1 tỷ [snippet].
- Current sector rate table not verified from official text.

---

## 2. Is there evidence of confusion, cash-flight or closures after lump-sum tax ended?

### Takeaway
Confusion and fear are well documented in 2026, especially among older market traders: they are willing to pay but fear making mistakes. Cash-only behaviour is documented **in 2025**, triggered by NĐ 70/2025 e-invoice rules. For 2026 I have only snippets of tax-office warnings. I found **no data on households closing or suspending** because of the reform.

### Cited Findings
- Tiền Phong, 23/06/2026 [secondary]:
  - Bà M. (Bến Thành) works "trong tâm trạng thấp thỏm vì sợ sai sót", struggles to save and print invoices.
  - Bà T.T. (An Đông, 30+ years): "Chúng tôi hoàn toàn không ngại đóng thuế". The problem is procedures and technology.
  - A Bình Tây trader says a phone cannot handle thousands of SKUs and hours of invoicing.
  - Bà Huệ, 65, grade-5 education, spent over 6 triệu on a cash register and e-invoice software and relies on her grandson to enter product codes.
  - Stalls have no room for computers, and fire rules limit adding electrical equipment.

  — [Tiền Phong](https://tienphong.vn/tieu-thuong-thap-thom-so-sai-sau-nua-nam-bai-bo-thue-khoan-post1853401.tpo)
- Older household owners are "lúng túng" over declarations, e-invoices and bookkeeping. Many long-running households were never registered and risk penalties. Early 2026. [snippet] — [Tiền Phong](https://tienphong.vn/xoa-bo-thue-khoan-ho-kinh-doanh-vua-lung-tung-so-sach-vua-lo-bi-phat-post1812580.html)
- Cheap restaurants and market stalls still "đếm đĩa" (count plates) and collect cash at the table, so revenue is hard to verify. Small operators' habit is the main barrier, not technology. [secondary, 26/05/2026] — [Nhân Dân](https://nhandan.vn/ocop/nguong-1-ty-dong-va-cu-hich-thay-doi-cach-quan-ly-ho-kinh-doanh-post964740.html)
- **Cash-only, 2025** [secondary, 04/06/2025]:
  - A Mỹ Đình restaurant said "Từ nay, quán thích tiền mặt hơn!".
  - A bánh mì shop in Vinh demanded cash.
  - Online sellers advised writing vague transfer memos or recording orders at 0đ.
  - Root causes cited: fear of being "soi" and misunderstanding the policy.
  - Mai Sơn (Cục Thuế) called for a reasonable timeline for small households.
  - No count of how many shops did this.

  — [Nhân Dân](https://nhandan.vn/tu-choi-chuyen-khoan-ne-hoa-don-ho-kinh-doanh-dang-tu-lam-kho-minh-post884522.html)
- Cash-only, 2026, **snippet only and dates unconfirmed**:
  - Thuế TP Hà Nội treats refusing transfers as a sign of concealing revenue.
  - Chi cục Thuế khu vực I says "chỉ nhận tiền mặt" signs do not reduce tax obligations.
  - A Chi cục Thuế khu vực II deputy calls it "cá biệt", caused by not understanding the rules.

  — [Thời báo Tài chính](https://thoibaotaichinhvietnam.vn/mot-bo-phan-ho-kinh-doanh-van-ne-thanh-toan-chuyen-khoan-de-che-giau-doanh-thu-193074.html), [VCCI](https://vcci.com.vn/tin-tuc/ho-kinh-doanh-khong-nhan-thanh-toan-bang-chuyen-khoan-nganh-thue-canh-bao), [VietnamPlus](https://www.vietnamplus.vn/nhan-tien-mat-khong-dong-nghia-ne-duoc-nghia-vu-thue-post1138617.vnp)
- A tax-authority warning on "tách hộ, chia nhỏ doanh thu" (splitting households to stay under 1 tỷ). [snippet] — [VCCI](https://vcci.com.vn/tin-tuc/nguong-chiu-thue-len-1-ty-dong-canh-bao-chieu-tach-ho-chia-nho-doanh-thu-de-ne-thue)
- Mixed inflows: a household that receives a 5tr gift from a relative into its business account must separate it and prove it is not revenue. Mixing accounts creates "áp lực giải trình". [secondary, 20/11/2025] — [VnEconomy](https://vneconomy.vn/chuyen-gia-khuyen-nghi-ho-kinh-doanh-tach-bach-dong-tien-de-giam-ganh-nang-giai-trinh.htm)
- Cục Thuế will "phân tích dữ liệu tờ khai, hóa đơn, dòng tiền" to catch concealment. 96 of 99 banks are connected to supply account information. [secondary, 14/07/2026] — [VCCI](https://vcci.com.vn/tin-tuc/cuc-thue-se-ho-tro-ho-kinh-doanh-ke-khai-dung-xu-ly-che-giau-doanh-thu)

### Inferences
- The emotional core is **fear of the declared account**: "every transfer is seen". It is not a tax bill. Most small households owe 0 at 1 tỷ. That fear pushes behaviour toward cash, which is directly against MoMo's interest in QR volume. An assistant that turns the fear into a clear number ("you are at 412tr, you owe 0; this 5tr from your sister is tagged as non-revenue") lines up with what MoMo cares about commercially.
- Do not pitch "hộ kinh doanh đóng cửa hàng loạt". There is no evidence for it.

### Gaps
- No 2026 count of cash-only shops and no closure or suspension statistics, despite 2 targeted searches.
- 2026 cash-refusal articles not opened, so their dates are unconfirmed.

---

## 3. Do the existing tax and bookkeeping tools actually reach the smallest vendors?

### Takeaway
**There is no adoption-share data.** The free supply aimed at tiny vendors is now dense, though:
- eTax Mobile, used by 2.72M households;
- voice-first ledgers (HKDO, Knote);
- bank apps (BIDV MyShop Pro, VCB, HDBank, Techcombank, VPBank);
- MISA's cash-flow reconciliation;
- free POS/tax bundles from Sapo, MISA and KiotViet.

The 315K cash-register e-invoice registrations suggest that only the above-1-tỷ segment has digitised its invoicing.

### Cited Findings
- Cục Thuế figures relayed by VCCI, 14/07/2026 [secondary]:
  - 315,260 households registered for cash-register e-invoices by 15/6/2026, up 56% since 31/12/2025;
  - 647,983 returns filed by 23/6/2026;
  - 99.54% filed electronically;
  - 95% of households notified their bank account;
  - **2.72M households and individual businesses (86%) actively use eTax Mobile.**
  - **Internal conflict:** the article says 586,857 returns were on time, "đạt 98,1%", but 586,857 / 647,983 ≈ 90.6%.

  — [VCCI](https://vcci.com.vn/tin-tuc/cuc-thue-se-ho-tro-ho-kinh-doanh-ke-khai-dung-xu-ly-che-giau-doanh-thu)
- **Household totals conflict:**
  - about 3.6M households (Nhân Dân, 2025) [secondary] — [Nhân Dân](https://nhandan.vn/tu-choi-chuyen-khoan-ne-hoa-don-ho-kinh-doanh-dang-tu-lam-kho-minh-post884522.html);
  - 2.72M = 86% implies about 3.16M (computed from VCCI);
  - a headline mentions "5 triệu hộ kinh doanh" [headline only, Tiền Phong].
- The **eTax Mobile virtual assistant** guides a 13-step declaration, shows estimated VAT and PIT and submits with OTP. It currently supports **only 01/CNKD (above 1 tỷ)**. 01/TKN for households at or below 1 tỷ must be filled in the app manually. No voice. [secondary, 16/09/2026] — [Thuế Hải quan](https://thuehaiquan.tapchikinhtetaichinh.vn/ho-kinh-doanh-co-the-ke-khai-nop-thue-qua-tro-ly-ao-tren-etax-mobile-167138.html)
- **HKDO**: the user speaks sales ("Bán 2 bánh gạo, 1 hộp sữa, thu tiền mặt…") and can correct by voice. It records cash or transfer and sums revenue by day, month and year. It explicitly targets market vendors, food stalls, grocery stores, hàng rong and older users. The article was written at the old 500tr threshold. Developer, price and users are not stated. [secondary, 04/03/2026] — [Thời báo Tài chính](https://thoibaotaichinhvietnam.vn/chiec-dien-thoai-hoa-thanh-ke-toan-hkdo-ke-khai-thue-cho-ho-kinh-doanh-duoi-500-trieu-bang-giong-noi-193073.html)
- **Knote**: voice ordering and payment, basic revenue tracking and QR transfer alerts for "hộ kinh doanh nhỏ và siêu nhỏ". It claims accent and noise tuning. No adoption numbers. [secondary, 26/06/2025] — [VnEconomy](https://vneconomy.vn/ly-giai-con-sot-ai-trong-cac-ho-kinh-doanh-len-don-bang-giong-noi-tien-loi.htm). Sapo has a "Tạo đơn bằng giọng nói" feature [snippet] — [Sapo](https://sapo.vn/sapo-6870.html)
- **BIDV MyShop Pro**, inside SmartBanking: income and expense tracking, catalogue, debts, an AI scan of purchase invoices, reports "phục vụ kê khai thuế". [secondary, 20/01/2026] — [Đại biểu Nhân dân](https://daibieunhandan.vn/gap-cuon-so-cu-ho-kinh-doanh-thanh-thoi-tren-app-ngan-hang-10404345.html). BIDV's CEO says BIDV can "recognize and sort business and personal flows" even in a personal account. [secondary, 20/11/2025] — [VnEconomy](https://vneconomy.vn/chuyen-gia-khuyen-nghi-ho-kinh-doanh-tach-bach-dong-tien-de-giam-ganh-nang-giai-trinh.htm)
- **Bank bundles**, 04/06/2026 [secondary]:
  - VCB: separates personal and business flows in Digibank, VCB OneQR, credit based on payment and invoice data;
  - HDBank: free software for 14 months, 3,000 e-invoices, free speaker;
  - Eximbank: free soundbox;
  - VPBank: all-in-one sales, accounting, e-invoice and tax;
  - Techcombank: T-Shop and Shopcash loans up to 1 tỷ;
  - Agribank: overdrafts up to 1 tỷ.
  - The tax authority is floating a "tờ khai gợi ý" (suggested return) built from linked data.

  — [Tuổi Trẻ](https://tuoitre.vn/ho-kinh-doanh-het-ghi-chep-thu-cong-chuyen-sang-quan-ly-dong-tien-tren-nen-tang-so-20260603224956376.htm)
- **MISA AMIS Kế toán HKD "Rà soát dòng tiền"**:
  - automatically compares actual receipts with e-invoice revenue and declared revenue;
  - classifies valid differences (deposits, prepayments, other-period invoices, discounts);
  - prints an explanation report for tax reviews.
  - Not stated: bank-statement import, personal-vs-business separation, AI.

  [primary vendor, 16/10/2026] — [MISA](https://amis.misa.vn/296915/amis-ke-toan-hkd-ra-soat-dong-tien-minh-bach-so-lieu-an-tam-ke-khai/)
- Free offers: MISA gives a free lifetime 6-in-1 bundle to households at or below 1 tỷ [snippet; source page unconfirmed] — candidate: [Techcombank blog](https://techcombank.com/thong-tin/blog/phan-mem-ke-khai-thue-ho-kinh-doanh). Sapo 6870 offers 2 years free plus 2,000 e-invoices [snippet] — [Sapo](https://www.sapo.vn/blog/phan-mem-mien-phi-cho-ho-kinh-doanh)
- MoMo: QR Doanh nghiệp in the household's name, speaker linked to the household bank account from 19/03/2026, pre-filled tax forms **"dự kiến"** (planned; snippet truncated, not confirmed live). — [MoMo 8587](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cap-nhat-moi-nhat-ve-giai-phap-nhan-tien-8587)

### Inferences
- Households below 1 tỷ probably interact mainly through eTax Mobile. This is unmeasured: only 648K returns had been filed by 23/6/2026.
- Rough computed ratio: about 315K e-invoice registrants out of about 3.2–3.6M households is roughly 9–10%. That fits "only the above-1-tỷ segment invoices". The rest interact mainly through eTax Mobile. This is an inference, not a measured adoption share.
- The street-vendor gap is **not** a missing ledger. HKDO, Knote and the bank apps exist. It is (a) trust and fear, (b) a mixed-inflow explanation the vendor can show to tax, and (c) 01/TKN not being supported by the eTax assistant. MoMo-native integration is the only differentiator a student team can claim.

### Gaps
- No survey of what share of households use any POS or bookkeeping app (2 searches).
- HKDO's maker, price and traction unknown. Knote traction unknown.

---

## 4. Candidate A: "Sổ thuế 0 đồng". A threshold and inflow guardian on MoMo rails for households at or below 1 tỷ

### Takeaway
It aligns well with MoMo's interest (QR volume, the account in the household's name, the tax roadmap). It is highly codeable. But **2026 pain evidence specific to households at or below 1 tỷ is thin**. The strong 2026 quotes come from traders struggling with e-invoices and cash registers, which is mostly the above-1-tỷ segment. The field is also **crowded**. The defensible core is a tested deterministic rules engine plus the anti-cash-flight framing ("chuyển khoản không làm bạn mất thêm đồng nào"). Inflow tagging may matter less than it seems on MoMo, because QR Doanh nghiệp is already a dedicated business account.

### Cited Findings
- **Target size**: households at or below 1 tỷ are the large majority. No verified count (§1 Gaps). MoMo claims about 500K tiểu thương/doanh nghiệp [MoMo tự công bố] — [Đại biểu Nhân dân 28/11/2025](https://daibieunhandan.vn/momo-ky-niem-15-nam-nguoi-khong-lo-fintech-viet-nam-dat-30-trieu-nguoi-dung-cong-nghe-ai-lam-chu-loi-van-hanh-10397472.html)
- **Pain evidence and its fit to this segment:**
  - Fear of mistakes and willingness to pay, from market traders. Their concrete struggles are e-invoices, cash registers and thousands of SKUs, so the fit to the at-or-below-1-tỷ segment is **partial**. [secondary, 23/06/2026] — [Tiền Phong](https://tienphong.vn/tieu-thuong-thap-thom-so-sai-sau-nua-nam-bai-bo-thue-khoan-post1853401.tpo)
  - Cross-location aggregation, "ghìm doanh thu" near 1 tỷ, and cheap stalls counting plates for cash. Fits this segment. [secondary, 26/05/2026] — [Nhân Dân](https://nhandan.vn/ocop/nguong-1-ty-dong-va-cu-hich-thay-doi-cach-quan-ly-ho-kinh-doanh-post964740.html)
  - Mixed inflows such as a 5tr gift needing explanation. This is an **adviser's recommendation before the reform**, not observed 2026 cases. [secondary, 20/11/2025] — [VnEconomy](https://vneconomy.vn/chuyen-gia-khuyen-nghi-ho-kinh-doanh-tach-bach-dong-tien-de-giam-ganh-nang-giai-trinh.htm)
  - Cash-only behaviour, from **2025** reporting [secondary, 04/06/2025] — [Nhân Dân](https://nhandan.vn/tu-choi-chuyen-khoan-ne-hoa-don-ho-kinh-doanh-dang-tu-lam-kho-minh-post884522.html). 2026 items are snippets only (§2).
  - Must register e-invoices within 30 days after the period in which cumulative revenue passes 1 tỷ [secondary] — [Sapo NĐ 141](https://www.sapo.vn/blog/nghi-dinh-141-2026-nd-cp). Heavy penalties if a household crosses 1 tỷ without registering [snippet, headline] — [VCCI](https://vcci.com.vn/tin-tuc/doanh-thu-vuot-1-ty-dong-nhung-chua-dang-ky-hoa-don-dien-tu-ho-kinh-doanh-bi-phat-nang)
- **MoMo already separates business from personal money**: each QR Doanh nghiệp equals a receiving account in the household's name, identified by its business registration, and from 19/03/2026 the speaker can link the household bank account. [primary, 20/03/2026] — [MoMo 8587](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cap-nhat-moi-nhat-ve-giai-phap-nhan-tien-8587)
- **Who already does it**:
  - Sapo Tax and KiotViet (ledger and forms; see the prior note).
  - MISA "Rà soát dòng tiền": reconciles receipts, invoices and declared revenue, and prints an explanation report [primary vendor, 16/10/2026] — [MISA](https://amis.misa.vn/296915/amis-ke-toan-hkd-ra-soat-dong-tien-minh-bach-so-lieu-an-tam-ke-khai/)
  - BIDV: claims business/personal sorting [secondary, 20/11/2025] — [VnEconomy](https://vneconomy.vn/chuyen-gia-khuyen-nghi-ho-kinh-doanh-tach-bach-dong-tien-de-giam-ganh-nang-giai-trinh.htm). MyShop Pro [secondary, 20/01/2026] — [Đại biểu Nhân dân](https://daibieunhandan.vn/gap-cuon-so-cu-ho-kinh-doanh-thanh-thoi-tren-app-ngan-hang-10404345.html)
  - VCB: personal/business separation in Digibank [secondary, 04/06/2026] — [Tuổi Trẻ](https://tuoitre.vn/ho-kinh-doanh-het-ghi-chep-thu-cong-chuyen-sang-quan-ly-dong-tien-tren-nen-tang-so-20260603224956376.htm)
  - HKDO: voice ledger [secondary, 04/03/2026] — [Thời báo Tài chính](https://thoibaotaichinhvietnam.vn/chiec-dien-thoai-hoa-thanh-ke-toan-hkdo-ke-khai-thue-cho-ho-kinh-doanh-duoi-500-trieu-bang-giong-noi-193073.html)
  - eTax assistant: 01/CNKD only [secondary, 16/09/2026] — [Thuế Hải quan](https://thuehaiquan.tapchikinhtetaichinh.vn/ho-kinh-doanh-co-the-ke-khai-nop-thue-qua-tro-ly-ao-tren-etax-mobile-167138.html)
  - MoMo itself: pre-filled forms "dự kiến" (planned) [primary] — [MoMo 8587](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/momo-cap-nhat-moi-nhat-ve-giai-phap-nhan-tien-8587)
  - A search for automatic "approaching 1 tỷ" alerts found only articles saying owners should track cumulative revenue; no product. [snippet] — [search incl. VCCI tách hộ](https://vcci.com.vn/tin-tuc/nguong-chiu-thue-len-1-ty-dong-canh-bao-chieu-tach-ho-chia-nho-doanh-thu-de-ne-thue)

### Inferences
- **Proposed AI actions** (the assistant acts, the user confirms):
  1. Takes cash sales by voice ("trưa nay bán 35 tô, 1 triệu 4"), so cash and QR sit in one revenue figure.
  2. Keeps cumulative revenue across locations and channels and **projects the date it will cross 1 tỷ** from the run-rate.
  3. On a projected crossing, pushes a checklist: register e-invoices within 30 days, switch to quarterly 01/CNKD.
  4. Reminds about notification deadlines from a versioned rules table, and pre-fills the 01/TKN-CNKD figures.
  5. Tags the rare non-sale inflows (refunds, own top-ups, family) with an audit note for a "bảng giải trình". This is secondary, because QR Doanh nghiệp is already a business-only account.
  6. Anti-cash message: "at your run-rate you owe 0 đ; cash does not change your obligation, it only makes your records weaker". This must be framed as compliance, not as advice on avoiding scrutiny.
- **Codeability in 3 days**: high.
  - Simulated MoMo transaction JSON.
  - A rules engine in plain code covering threshold, aggregation, deadline versions and the crossing checklist, with a unit-test table.
  - An LLM only for parsing voice or memos and writing Vietnamese text.
  - Vietnamese quality of browser speech recognition was not tested. GDT e-invoice lookup was **not tested**, so do not promise it.
- **Why not a GPT wrapper**: obligations come from a versioned rules table with tests. The LLM never decides a legal outcome.
- **Main risks**:
  - Legal accuracy: the notification frequency already conflicts across sources (§1), and the effective date and the 15% bracket bound are unverified. Rules must cite the consolidated official text.
  - Weak segment-specific 2026 evidence (see the takeaway).
  - Crowded field, and MoMo-staff judges may see it as MoMo's own roadmap.
  - Inflow tagging is partly redundant with QR Doanh nghiệp.
  - A "non-revenue" tag can be misused to hide sales: keep an audit trail and never auto-exclude.

### Gaps
- Whether Sapo, KiotViet or MISA already forecast the threshold-crossing date: not checked feature by feature.
- Whether MoMo's pre-filled form is live by 28/11/2026: unknown.
- How often households mix personal inflows into QR Doanh nghiệp: unknown.

---

## 5. Candidate B: "Bảng kê chợ đầu mối". Input-cost evidence for food stalls above 1 tỷ

### Takeaway
The pain is real for food stalls that buy fresh produce from farmers and wholesale markets without invoices. **It only matters for households on the income (revenue − cost) method**: mandatory above 3 tỷ, optional between about 1 and 3 tỷ [snippet]. Street vendors at or below 1 tỷ do not need it. The segment is narrower and more served, but the AI action is concrete.

### Cited Findings
- Food stalls buying from farmers and wholesale markets worry these costs will not be accepted. Vũ Hồng Long (Thuế Hà Nội) said a cost must be real, related to the business and documented, and single payments of 20tr or more must be non-cash. For purchases straight from producers, households can prepare a **bảng kê on form 02/TNDN (TT 20/2026)** with seller ID, quantity, price and value, recording the seller's CCCD for individuals. It must be backed by orders, delivery notes and payment records. The article does not say which households need it. [secondary, 21/07/2026] — [VOV](https://vov.vn/kinh-te/mua-nguyen-lieu-tu-cho-dau-moi-lam-the-nao-de-duoc-tinh-chi-phi-post1317147.vov)
- 02/TNDN replaces 01/TNDN from 12/3/2026 under TT 20/2026. Sources conflict. [snippet] — [thuvienphapluat](https://thuvienphapluat.vn/phap-luat/chu-de/bang-ke-thu-mua-hang-hoa-khong-co-hoa-don), [MISA AMIS 4 mẫu bảng kê](https://amis.misa.vn/?p=260707)
- Opening inventory at 31/12/2025 could be declared, deadline 20/4/2026, as a deductible base for 2026. [snippet] — [thuvienphapluat](https://thuvienphapluat.vn/phap-luat/ho-tro-phap-luat/huong-dan-ke-hang-ton-kho-2025-phuc-vu-ke-khai-thue-2026-717559-262696.html)
- **Who already does it**: BIDV MyShop Pro scans purchase invoices with AI [secondary, 20/01/2026] — [Đại biểu Nhân dân](https://daibieunhandan.vn/gap-cuon-so-cu-ho-kinh-doanh-thanh-thoi-tren-app-ngan-hang-10404345.html). MISA and Sapo publish bảng kê templates and guides [snippet] — [Sapo](https://www.sapo.vn/blog/cach-xu-ly-khi-khong-co-hoa-don-dau-vao)

### Inferences
- No tool surfaced that builds a 02/TNDN bảng kê from voice or from a photo of a handwritten wholesale slip (1 targeted search). Not proof of a gap.
- **Proposed AI action**: photograph a handwritten "phiếu chợ" or say "sáng nay lấy 20 ký thịt heo chị Lan chợ Bình Điền 95 nghìn một ký, chuyển khoản". The assistant extracts the line items, matches them to the MoMo outgoing payment, keeps a supplier book (name, CCCD entered once), flags cash payments of 20tr or more, and exports the 02/TNDN table each period.
- **Codeability**: medium. Vision OCR on handwriting is the risky part; demo with 5–10 staged photos. The 02/TNDN field schema and the deterministic checks (≥20tr non-cash, required fields) are testable.
- **Why not a GPT wrapper**: deterministic form validation, matching to payments, supplier ledger. The LLM only extracts.
- **Risks**:
  - Narrow segment; MoMo's base skews smaller.
  - Collecting farmers' CCCD is a privacy burden.
  - Whether a given household may deduct costs depends on its chosen method, so the legal accuracy risk is high.
  - Form-version conflict (01 vs 02/TNDN).

### Gaps
- Share of food stalls above 1 tỷ on the income method: unknown.
- Form 02/TNDN fields not read from the official circular.

---

## 6. Candidate C: Credit. A "góp ngày" true-cost checker plus a Tết working-capital plan

### Takeaway
It fits a finance-assistant-plus-anti-scam story. The **timing argument** (informal lending peaks at year-end, and Tết 2027 falls in February) rests on an undated Báo Đầu Tư snippet whose URL looks old. Recent trader-specific evidence is **weak**: one Feb 2024 market case, 2025 enforcement cases, undated pieces and lender marketing. It also creates a conflict of interest with MoMo's own lending.

### Cited Findings
- **Target size**: no count of traders who use informal credit was found. The only number is one lender serving "gần 100 tiểu thương" (2024, below).
- MoMo Vay Nhanh added a package "từ 5 triệu cho Chủ cửa hàng". Lender: **VietCredit**. Term from 1 month, early repayment allowed. No rate, no revenue-based eligibility, no repayment deducted from sales. [primary, 14/04/2026] — [MoMo](https://www.momo.vn/tin-tuc/thong-bao/hot-vay-nhanh-nay-da-co-goi-vay-tu-5-trieu-cho-8622)
- Other Vay Nhanh lending partner: **MCredit** ("chào mừng đối tác mới MCredit") [snippet, date unknown] — [MoMo](https://www.momo.vn/tin-tuc/thong-bao/vay-nhanh-chao-mung-doi-tac-moi-mcredit-duyet-vay-4466)
- The Vay Nhanh product page example quotes 3.24%/tháng on principal for a 25tr loan, dated 19/10/2026; limits up to 100tr. [snippet] — [MoMo Vay Nhanh](https://www.momo.vn/vay-nhanh). A 0% shop-owner promotion ran around 10/08/2026 [snippet].
- MoMo pitches credit scoring from real transaction data for tiểu thương. [primary, 11/07/2025, per prior notes] — [MoMo](https://www.momo.vn/tin-tuc/thong-cao-bao-chi/bo-giai-phap-tai-chinh-tu-momo-giup-tieu-thuong-7891)
- Unlicensed "góp ngày" loans commonly run at 15–50%/tháng. [snippet, lender marketing (Home Credit), May 2026] — [Home Credit](https://www.homecredit.vn/blog/vay-tien-gop-ngay-la-gi-clx)
- One lender gave nearly 100 small traders daily-installment loans at 108–432%/năm. [snippet, Feb 2024] — [Người Quan Sát](https://nguoiquansat.vn/cho-tieu-thuong-o-cho-vay-nang-lai-mot-doi-tuong-bi-bat-giu-khan-cap-113462.html)
- Other cases [snippet, 2025]: a "tiền góp, tiền đứng" ring behind a smoothie shop at 180–360%/năm, arrested 8/2025 — [Nhà Đầu Tư](https://nhadautu.vn/triet-pha-duong-day-cho-vay-nang-lai-nup-bong-quan-sinh-to-d98551.html). A woman in Quảng Trị was forced into 48 loans totalling 348tr from a first 5tr loan — [24hmoney](https://24hmoney.vn/news/tin-dung-den-o-quang-tri-nhieu-nguoi-roi-vao-vong-xoay-no-nan-c26a2680971.html)
- Informal lending "bùng phát mạnh nhất vào dịp cuối năm". [snippet, undated, URL looks old] — [Báo Đầu Tư](https://baodautu.vn/cuoi-nam-tin-dung-den-nhieu-dat-dien-d91533.html). Traders take "tín dụng đen theo ngày… qua cò mồi" for lack of bank paperwork [snippet, undated] — [VnBusiness](https://vnbusiness.vn/het-lo-lang-tieu-thuong-ho-hoi-den-ngan-hang-vay-von.html)
- VCB offers unsecured credit based on payment and invoice data. Techcombank offers Shopcash loans up to 1 tỷ; Agribank overdrafts up to 1 tỷ. [secondary, 04/06/2026] — [Tuổi Trẻ](https://tuoitre.vn/ho-kinh-doanh-het-ghi-chep-thu-cong-chuyen-sang-quan-ly-dong-tien-tren-nen-tang-so-20260603224956376.htm)
- **Who already does it**: generic loan calculators, and Credizen explains converting daily rates to annual (0.7%/ngày ≈ 255%/năm). None targets góp-ngày offers or traders. [snippet] — [Credizen](https://www.credizen.net/vi-VN/blog/giao-duc-tai-chinh/lai-suat-vay-online-cach-tinh/). Only 1 search. Not proof of a gap.

### Inferences
- **Proposed AI action**:
  1. The trader forwards a Zalo message, a photo of a loan slip or a voice note ("vay 10 triệu, nhận 9 triệu, góp 120 nghìn mỗi ngày 100 ngày").
  2. The assistant extracts the terms and computes the true effective annual rate (IRR from the cash-flow schedule), total cost and red flags: interest deducted upfront, kept ID papers, rollover.
  3. It compares against licensed options in general terms.
  4. It sizes the Tết stock-up need from last year's simulated MoMo sales, so the trader borrows less.
- **Why not a GPT wrapper**: the IRR/APR engine and the red-flag rules are deterministic and easy to unit-test. This is the best "not a wrapper" story of the four.
- **Codeability**: high. IRR is a few lines of code. Extraction from text or voice is the only LLM step.
- **Risks**:
  - An honest effective-rate display may show MoMo's own partner loans are expensive. 3.24%/month on principal is far above bank rates [snippet], so this is a delicate pitch to MoMo judges.
  - Recommending a specific loan is regulated advice.
  - The legal interest cap for civil loans must be verified (not checked here).
  - Weak recent evidence makes the Tiềm năng tác động claim fragile.

### Gaps
- No 2025–26 survey of informal credit use among small traders, and no target-user count.
- The legal civil-loan interest cap was not verified in this session.
- Repayment structure and real APR of MoMo's merchant loans not verified.

---

## 7. Candidate D: Accepting payments from foreign tourists (cross-border QR)

### Takeaway
Growth is real but rests on NAPAS's own figures. The merchant-side pains (refunds, lookup, reconciliation) are rails problems, not AI problems. MoMo is absent from the VietQRGlobal coverage I read. **Kill for this contest.**

### Cited Findings
- NAPAS QR links cover 6 markets: China, Korea, Thailand, Laos, Cambodia, Singapore. Thai, Lao and Cambodian visitors made about 8x more transactions (about 6x the value) in 8 months of 2026. Chinese VietQRGlobal transactions rose 3x in count and 4x in value after 4 months. The fee is about 1.5% versus 2.4–3% on international cards. No POS needed. NAPAS: "P2P QR chưa đáp ứng đầy đủ nhu cầu tại điểm bán", meaning refunds, lookup, disputes and reconciliation. **MoMo not mentioned.** [secondary, 25/09/2026] — [VnBusiness](https://vnbusiness.vn/don-bay-tu-qr-xuyen-bien-gioi-du-khach-quet-ma-nhu-o-nha-ho-kinh-doanh-giam-nua-chi-phi.html)
- Weixin Pay can scan VietQR from 6/8/2026. [snippet] — [Tuổi Trẻ](https://tuoitre.vn/ma-qr.html)
- Grab already does AI menu translation. [snippet] — [Grab](https://www.grab.com/inside-grab/stories/automation-ai-menu-translations/)

### Inferences
- The AI part ("translate the menu and price, explain to the tourist") is a GPT wrapper and already covered by Grab. The real fixes need NAPAS and bank rails.

### Gaps
- Whether a MoMo QR Doanh nghiệp can receive VietQRGlobal payments: not found.

---

## 8. Thin-scope directions: Zalo customer care, marketing content, menu and pricing, payroll, wholesale purchasing, voice ledger

### Takeaway
Each got one shallow search, except marketing content, which got none. All are either covered by incumbents or fail the GPT-wrapper test. **None shortlisted.** That is not a claim that nobody needs them.

### Cited Findings
- **Zalo customer care**: Sapo and MISA sell Zalo/OA chatbots that advise and close orders. Zalo reportedly merged ZNS and UID messages into "ZBS Template Message" from 01/01/2026, which allows proactive messages by phone number [snippet, vendor; verify against Zalo docs]. — [Sapo chatbot Zalo OA](https://www.sapo.vn/cap-nhat-tinh-nang/tich-hop-instagram-zalo-zalo-oa-vao-chatbot-ai), [MISA Zalo](https://amis.misa.vn/64134/)
- **Menu, pricing and promotions for food stalls**: Grab already offers AI dish descriptions, a Merchant Menu Assistant, menu translation and a GrabMerchant AI Assistant. In Thailand that assistant has passed 295K stores, 40% of them regular users, and "analyse and recommend menu changes" is the top query. Rollout to Vietnam was announced for mid-2026. [snippet] — [Grab GenAI menu](https://www.grab.com/inside-grab/stories/how-we-use-genai-to-help-grabfood-menu-items-stand-out/), [Grab AI assistant](https://www.grab.com/inside-grab/stories/grabx-ai-merchant-assistant/), [Naewna (TH)](https://www.naewna.com/n/?p=163045)
- **Marketing content**: not searched in this session. The earlier note found no MoMo AI promo designer (1 search).
- **Payroll for micro shops**: MISA's AgentWork page for grocery stores and mini-marts covers AI sales agents, orders and inventory. No timekeeping or payroll for micro shops on that page; HR exists elsewhere on MISA AMIS. [primary vendor, undated] — [MISA AgentWork](https://amis.misa.vn/agentwork/giai-phap-ho-kinh-doanh/tap-hoa-sieu-thi-mini/). No pain evidence was gathered.
- **Wholesale purchasing from chợ đầu mối**: wholesale and traditional markets still supply about 60% of consumer goods. HCMC wholesale markets take 7,000–8,500 tonnes a night. No named B2B ordering platform for market traders was found; Freso serves HoReCa. [snippet] — [VCCI](https://www.vcci.com.vn/tin-tuc/tu-cho-que-toi-thuong-mai-dien-tu-tieu-thuong-bat-nhip-chuyen-doi-so-de-but-pha), [VnEconomy chợ đầu mối](https://vneconomy.vn/tpho-chi-minh-tai-dinh-vi-mang-luoi-phan-phoi-nong-san-qua-cho-dau-moi.htm)
- **Voice ledger for street vendors**: HKDO (04/03/2026), Knote (06/2025) and Sapo voice orders already exist (§3).

### Inferences
- Wholesale ordering is a two-sided marketplace. It cannot be demoed credibly on simulated data in 3 days, and the brief gives no MoMo hook.
- Menu, promotions and Zalo replies are LLM text generation: weak on Sáng tạo, and Grab already owns food-stall menu AI.

### Gaps
- No evidence was collected on payroll pain for micro shops or on marketing-content pain.

---

## 9. Ranked shortlist and killed directions

### Takeaway
Nothing here is greenfield. **A (threshold and inflow guardian) and C (góp-ngày true-cost checker) are close to a toss-up.**
- A wins on MoMo alignment and on how much 2026 evidence exists, but it is crowded and its segment-specific pain is thin.
- C wins on Sáng tạo and is clearly not a GPT wrapper, but its evidence is from 2024–25 and it touches MoMo's own loan pricing.
- B is a niche fallback.

### Cited Findings
- Sources for each rank are in §4–§8. No new findings here.

### Inferences
**Ranked shortlist**
1. **A. "Sổ thuế 0 đồng" threshold and inflow guardian for households at or below 1 tỷ, MoMo-native.**
   - Why first, by a small margin: it directly serves MoMo's stated agenda (QR Doanh nghiệp in the household's name, planned pre-filled forms, keeping merchants off cash) and it is the safest to finish to a high standard in 3 days.
   - The differentiator must be the crossing-date forecast, the versioned rules engine with tests, and the anti-cash framing. A ledger is not a differentiator.
   - Caveats: crowded (MISA rà soát dòng tiền, BIDV, VCB, Sapo, HKDO, MoMo's own plan); thin 2026 pain evidence for this segment; inflow tagging partly redundant with QR Doanh nghiệp; the notification rule is already contested.
2. **C. Góp-ngày X-ray plus Tết capital plan.**
   - Most creative. A deterministic IRR engine plus red-flag rules. Bridges the finance-assistant and anti-scam tracks.
   - The conflict is milder than it looks: even about 3.24%/month [snippet] is far below góp ngày at 15–50%/month [snippet]. So "move traders from illegal lenders to licensed credit" is a pitch MoMo can accept, as long as the tool shows the true rate for every lender.
   - Caveats: no recent trader-specific data; legal interest cap unverified; regulated-advice risk.
   - Pick C over A if the team prioritises Sáng tạo over evidence.
3. **B. Bảng kê chợ đầu mối builder for food stalls on the income method.**
   - Concrete AI action (photo or voice to 02/TNDN) with a deterministic validator.
   - Caveats: narrow segment above 1 tỷ; CCCD privacy; form-version conflict; BIDV MyShop Pro already scans purchase invoices.
4. (No fourth. Combining A and B into "one tax companion" would dilute the demo.)

**Killed directions**
- **Tax rate and filing assistant for street vendors**: at or below 1 tỷ they owe 0. The eTax assistant, Sapo, MISA, KiotViet and MoMo's plan cover filing.
- **Standalone voice sales ledger**: HKDO, Knote, Sapo voice orders.
- **Cross-border tourist QR helper**: the problems are in the payment rails; MoMo is not in the coverage; menu translation is a wrapper already done by Grab.
- **Zalo customer-care bot, promotions and marketing content, menu and pricing advice**: covered by Sapo/MISA chatbots and Grab Merchant AI, and all are GPT wrappers. Evidence was thin (one or zero searches each).
- **Wholesale ordering**: a two-sided marketplace that cannot be demoed on simulated data in 3 days.
- **Micro-shop payroll**: no pain evidence collected; low AI action.
- **"Hộ kinh doanh đóng cửa" narrative**: no data. Do not use it in the pitch.

### Gaps
- Feature-level comparison of A against Sapo Tax, KiotViet and MISA for crossing-date forecasting: not done. Do it before committing.
- Official consolidated texts (NĐ 68 as amended by NĐ 141, TT 18 as amended by TT 50, TT 20/2026 form 02/TNDN) still need to be read. Every rule in A or B depends on them.
- Unverified legal points:
  - the official NĐ 141 text and its effective date;
  - the lower bound of the 15% PIT bracket;
  - notification frequency at or below 1 tỷ;
  - the civil-loan interest cap, for C.
