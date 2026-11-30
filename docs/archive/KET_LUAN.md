# Kết luận: kiểm chứng ý tưởng và hướng đi cho MoMo Tech Contest 2026

Ngày viết: 28/11/2026 (cập nhật sau vòng research mở rộng) · Hạn nộp: 23:59:59 03/12/2026 · Đề xuất nộp nội bộ trước 12:00 03/12
Bằng chứng chi tiết có nhãn độ mạnh nằm trong 2 báo cáo:
- Vòng 1, kiểm chứng ý tưởng gốc: [`reports/Kiểm chứng ý tưởng MoMo Tech Contest.md`](reports/Kiểm%20chứng%20ý%20tưởng%20MoMo%20Tech%20Contest.md)
- Vòng 2, mở rộng hướng: [`reports/Mở rộng hướng ý tưởng MoMo Tech Contest.md`](reports/Mở%20rộng%20hướng%20ý%20tưởng%20MoMo%20Tech%20Contest.md)

Ghi chú gốc nằm trong `research_notes/`.

Nhãn độ mạnh dùng trong file này:
- **[P]**: nguồn gốc (trang của chính tổ chức, hoặc lời quan chức được trích trực tiếp).
- **[S]**: báo chí thuật lại.
- **[snip]**: chỉ thấy trong kết quả tìm kiếm, chưa mở trang.
- **[MoMo tự công bố]**: số do MoMo đưa ra, không nêu phương pháp.
- **[đo]**: đội research tự đo ngày 28/11 từ IP dân cư Việt Nam.

---

## 0. Việc phải chốt trước tiên

**Đội đã đăng ký hợp lệ trước 23:59:59 ngày 27/11 chưa?** Đội cần 2–3 sinh viên, 18–23 tuổi. Sau đăng ký không được đổi thành viên (FAQ "Sau khi đăng ký có được đổi hoặc thêm thành viên không?"). Nếu chưa đăng ký thì không cần đọc tiếp.

---

## 1. Kết luận về ý tưởng hiện tại (dán link → 3 agent → thẻ quyết định)

**Không giữ nguyên. Nỗi đau có thật nhưng ý tưởng đặt sai chỗ, và gần như không qua được câu hỏi "có phải GPT wrapper không".**

| # | Phát hiện | Độ mạnh | Hệ quả |
|---|---|---|---|
| 1 | "8.000 tỷ" là **ước tính** của Phó Cục trưởng A05 cho **mọi loại** lừa đảo năm 2025, nêu tại diễn đàn do MoMo đồng tổ chức. Mọi chuỗi số chính thức đang **giảm**: tỷ lệ nạn nhân theo NCA từ 0,45% xuống 0,18%. | [P] [Đại biểu Nhân dân 14/05/2026](https://daibieunhandan.vn/pho-cuc-truong-a05-bo-cong-an-bao-ve-nguoi-dung-la-bao-ve-dong-mau-cua-kinh-te-so-10416937.html), [S] [Thanh Niên 07/01/2026](https://thanhnien.vn/lan-dau-sau-nhieu-nam-so-nan-nhan-lua-dao-truc-tuyen-tai-viet-nam-giam-185260107144851366.htm) | Không được dùng số này làm quy mô cho "lừa mua sắm". Không pitch "lừa đảo đang bùng nổ". |
| 2 | Không có nguồn Việt Nam nào 2024–2026 cho tỷ trọng shop giả hay link giả. Top 5 của NCA 2025 là: mạo danh công an, trúng thưởng, đầu tư, shipper giả, tình cảm. Mua sắm **không** nằm trong top 5. | [S] Thanh Niên (như trên) | Lừa mua bán chỉ nên đóng khung là "nhiều vụ, giá trị nhỏ, ít trình báo" (chỉ 32% nạn nhân trình báo). |
| 3 | Lừa mua bán chủ yếu xảy ra **ngoài sàn**: bài đăng hoặc chat Facebook/Zalo đòi cọc, web nhái, shipper giả. Trên Shopee và TikTok Shop, tiền đi qua sàn. | [S] [VnEconomy 06/11/2025](https://vneconomy.vn/uy-ban-canh-tranh-quoc-gia-canh-bao-5-hinh-thuc-lua-dao-truc-tuyen-thuong-mai-dien-tu.htm) | Đầu vào thật là **đoạn chat, ảnh chụp, STK, QR**, không phải link sản phẩm. |
| 4 | Shopee chỉ trả về vỏ trang rỗng, API trả 403. TikTok Shop trả trang "Security Check". Lazada đọc được; Tiki đọc được nhưng mong manh. Kết quả mới đo từ IP dân cư, chưa thử từ AWS. | [đo] | Link Shopee là thứ người dùng dán nhiều nhất nhưng không đọc được. Sản phẩm đóng băng 8 ngày mà phụ thuộc scraping là rủi ro sập ngay trước mặt giám khảo. |
| 5 | "Dán link nhận phán quyết" đã có: chatbot Zalo của Chống Lừa Đảo (nhận cả URL, số điện thoại, ảnh tin nhắn), nTrust (STK, web, QR), Norton Genie, Chrome/Gemini. | [P] [ChongLuaDao 21/01/2026](https://chongluadao.vn/blog/en/2026/01/huong-dan-su-dung-chatbot-ai-cua-chong-lua-dao-tren-zalo/), [P] [ntrust.vn](https://ntrust.vn/) | Tiêu chí Sáng tạo thấp. |
| 6 | Chân ngân sách: MoMo đã có giới hạn chi tiêu theo hạng mục và tự cảnh báo khi sắp hoặc đã vượt. MoMo nói hơn 3 triệu người dùng mỗi tháng. Không có dữ liệu nào cho thấy người dùng chịu khai thu nhập. Chỉ 21% tin GenAI ở khâu quyết định cuối. | [P] [momo.vn/quan-ly-chi-tieu](https://www.momo.vn/quan-ly-chi-tieu), [MoMo tự công bố], [P] Decision Lab | Chân yếu. Thêm vào đó, "khuyên đừng mua" đi ngược doanh thu Ví Trả Sau của MoMo. |
| 7 | Chân "cách trả rẻ nhất": không tìm thấy một bằng chứng nỗi đau nào, và không có nguồn dữ liệu voucher nào truy cập được. | không có nguồn | Bỏ. |
| 8 | Đa agent: BTC phát cho 200 đội mẫu code `sample-multi-agent-orchestration-chat-on-agentcore`. | [P] FAQ "Tài liệu và code mẫu AWS AgentCore ở đâu?", techday.momo.vn | Multi-agent sẽ là mặc định của rất nhiều bài. Đó không phải điểm sáng tạo. |
| 9 | Đề định nghĩa Trợ lý AI là "hiểu nhu cầu và **hành động thay người dùng**". | [P] đề thi | Thẻ quyết định chỉ là lời khuyên, nên khớp yếu với định nghĩa này. |

**Phép thử wrapper:** nếu thay LLM bằng model khác, bản hiện tại gần như không còn gì riêng. Chưa có bộ eval, chưa có dữ liệu riêng, tín hiệu tất định chỉ phủ được tên miền và Lazada/Tiki, và "hành động" chỉ là một lời khuyên.

### Đánh giá 2 tài liệu trước

- **Spec ngày 25/11 (artifact):** khung kỷ luật tốt. Spec tự nêu điểm yếu, có điều kiện giết ý tưởng, và đã cảnh báo đúng về Grok cũng như rủi ro scraping. Ba chỗ sai hoặc lỗi thời:
  - Dùng 8.000 tỷ làm luận cứ cho lừa mua sắm.
  - Giả định đầu vào là link sàn.
  - Kế hoạch ablation 40 kịch bản × 5 biến thể không vừa 3 ngày.
  
  Spec cũng chưa biết hai mục FAQ: BTC không cấp API/sandbox MoMo, và BTC phát mẫu multi-agent.
- **`momo_check_first.md`:** các khuyến nghị kỹ thuật đều **đúng và giữ nguyên**: bỏ agent Thanh toán, điều phối bằng code cứng, Thẻ Quyết Định là màn chính, cắt sớm khi rõ cờ đỏ, có kịch bản mẫu bấm một phát là chạy, dùng màn thanh toán mô phỏng. Chỗ chưa đúng: tài liệu vẫn giả định đầu vào là link Shopee/Lazada, và vẫn cân nhắc phương án 2 agent đối đầu, trong khi bằng chứng ở trên cho thấy cả hai không cần thiết.

---

## 2. Hướng đề xuất

> **Hướng chọn đã đổi hai lần trong ngày 28/11. Lý do nằm trong mục 3.** Không ứng viên nào sống sót nguyên vẹn qua một lượt kiểm "đã có ai làm chưa" riêng cho nó: cái nào cũng có người làm một phần. Vì vậy hướng được chọn theo 4 phép thử dưới đây, không theo cảm giác.
>
> 1. **Hành động:** code thực hiện hành động thật trong demo, một giám khảo tự bấm được.
> 2. **Con số:** có kết quả đo được mà một LLM trơn làm không được, và không đúng sẵn do cách dựng bài test.
> 3. **Không thêm bước:** người dùng không phải làm gì mà bình thường họ không làm.
> 4. **Nhất quán:** không mâu thuẫn với các phát hiện trước đó.

### Hướng chọn: "Người Thân Trong Vòng", trợ lý chặn lừa đảo có người thân tham gia, cho ví của bố mẹ lớn tuổi

Đây là tên tạm; đội tự đặt tên, không dùng thương hiệu MoMo.

**Định vị:** Trợ lý AI ở vai trợ lý thanh toán cho gia đình, kiêm Chống lừa đảo.

**Ai dùng:**
- Bố mẹ trên 60 tuổi **tự chọn bật** tính năng.
- Con cái đóng vai "người thân tin cậy".

**Luồng (bố mẹ không phải thêm bước nào):**
1. **Code phát hiện lệnh chuyển bất thường từ ví của bố mẹ.** Quy tắc cấu hình được: người nhận mới kèm số tiền ≥ ngưỡng, người nhận bị gắn nhãn rủi ro (mô phỏng), nhiều lệnh dồn dập trong thời gian ngắn, chuyển lúc khuya.
2. **Code giữ lệnh lại.**
3. **Hỏi bố mẹ 2–3 câu bằng chữ, cỡ chữ to.** **Code chọn câu hỏi từ một bộ câu cố định** theo loại cờ đã bật; LLM không tự đặt câu hỏi, để eval chạy lặp lại được. Các câu này được thiết kế để phá kịch bản cô lập mà kẻ gian dựng lên:
   - "Ai bảo bác chuyển khoản này?"
   - "Người đó có dặn đừng nói với ai không?"
   - "Bác đã gặp người nhận ngoài đời chưa?"

   LLM rút câu trả lời thành dữ liệu có cấu trúc: mục đích tự khai, quan hệ tự khai, có bị dặn giữ bí mật không, có bị hối thúc không, có ai xưng là cơ quan nhà nước không.
4. **Code đối chiếu câu trả lời với sổ giao dịch và danh sách gia đình.** Các tín hiệu mâu thuẫn:
   - Bố mẹ nói "chuyển cho con", nhưng STK không có trong danh sách gia đình hoặc tên chủ tài khoản không khớp.
   - Có người xưng "công an", "toà án" hay "ngân hàng" nhưng tiền đi vào **tài khoản cá nhân**: cờ đỏ cứng.
   - Bị dặn giữ bí mật: cờ đỏ.
5. **AI viết bản tóm tắt 3 dòng gửi con, kèm bằng chứng. Code quyết định mức độ.** Con có 3 nút: **Duyệt / Từ chối / Gọi mẹ ngay**.
   **Ba mức, do code tính sau bước check-in:**
   - **Xanh:** nhả lệnh ngay, chỉ ghi log, không làm phiền con.
   - **Vàng:** giữ lệnh, gửi tóm tắt cho con.
   - **Đỏ:** giữ lệnh, con phải hành động (hoặc theo chính sách hết giờ ở bước 6).
6. **Chính sách khi con từ chối hoặc không trả lời.** Đây là câu giám khảo chắc chắn hỏi. Bố mẹ chọn chính sách lúc bật tính năng, và đây là quyết định của chính họ, không phải con có quyền phủ quyết. Mặc định đề xuất:
   - **Cờ đỏ:** giữ tối đa 24 giờ, tinh thần giống thời gian chờ trong công văn 6190. Hết 24 giờ, bố mẹ xác nhận lại lần hai sau khi đọc cảnh báo.
   - **Cờ vàng:** nhả lệnh sau 30 phút nếu bố mẹ xác nhận lại.
   - **Con từ chối:** huỷ lệnh, tạo báo cáo lừa đảo có cấu trúc.
   - **Tắt tính năng:** kẻ gian sẽ bảo nạn nhân tắt đi. Vì vậy tắt phải **báo cho con** và chỉ có hiệu lực **sau 24 giờ**.

**Vì sao hướng này qua được 4 phép thử:**
- **Hành động:** code giữ lệnh, hỏi, đối chiếu, nhả lệnh hoặc huỷ, rồi tạo báo cáo.
- **Con số:** có bộ eval với câu trả lời đã bị kẻ gian mớm (xem dưới).
- **Không thêm bước:** bố mẹ chỉ bật một lần; trợ lý tự kích hoạt khi có lệnh bất thường.
- **Nhất quán:** phủ đúng nhóm mạo danh công an mà hướng cũ phải loại trừ. Mạo danh công an là kiểu lừa số 1 theo NCA 2025 ([LSVN](https://lsvn.vn/mao-danh-cong-an-la-hinh-thuc-lua-dao-pho-bien-nhat-nam-2025-a168055.html) [S]), và lần này kịch bản qua điện thoại cũng bị chặn ở bước chuyển tiền.

**Bằng chứng và lý do làm bây giờ:**
- Đại biểu Quốc hội đề xuất đúng cơ chế này ngày 13/11/2026: "cảnh báo nhiều tầng hoặc xác thực liên kết với người thân" khi người cao tuổi chuyển tiền bất thường. Bộ trưởng Công an chưa trả lời điểm này. ([Dân trí 13/11/2026](https://dantri.com.vn/thoi-su/dai-bieu-de-xuat-xac-thuc-voi-nguoi-than-khi-nguoi-cao-tuoi-chuyen-tien-bat-thuong-20261113161500170.htm) [S])
- Một chuyên gia viết trên VnEconomy đề xuất "người giám hộ tài chính" nhận thông báo song song và đồng xác nhận giao dịch lớn. ([VnEconomy 05/02/2026](https://vneconomy.vn/an-ninh-tai-chinh-nguoi-cao-tuoi-nang-tam-vi-the-quoc-gia-tu-long-nhan-van-ky-tri.htm) [S])
- NHNN: công văn 6190 chỉ **khuyên** "thành viên trong gia đình… hỗ trợ người thân", không đặt ra cơ chế nào, và không nhắc đến ví điện tử. ([SBV 23/07/2026](https://sbv.gov.vn/en/w/-kh%C3%A1ch-h%C3%A0ng-ch%E1%BB%A7-%C4%91%E1%BB%99ng-l%E1%BB%B1a-ch%E1%BB%8Dn-h%E1%BA%A1n-m%E1%BB%A9c-giao-d%E1%BB%8Bch-v%C3%A0-th%E1%BB%9Di-gian-ch%E1%BB%9D-ph%C3%B9-h%E1%BB%A3p-) [P])
- Từ 28/9/2026, lương hưu và trợ cấp xã hội được nhận qua ví điện tử liên kết VNeID. ([VOV](https://vov.vn/xa-hoi/nguoi-dan-co-the-nhan-an-sinh-xa-hoi-qua-vneid-tu-ngay-289-post1326252.vov) [S]) Chưa xác nhận MoMo nằm trong danh sách được nhận.
- Một vụ cho thấy cơ chế cô lập: cụ bà ở Lào Cai mất hơn 500 triệu vì công an giả, bị dặn "không được nói với ai". Tiền mất qua ngân hàng, không qua ví, nên vụ này là bằng chứng về **cách kẻ gian thao túng**, không phải về quy mô thiệt hại trên ví. ([Báo Lào Cai 26/08/2026](https://baolaocai.vn/ky-1-nguoi-cao-tuoi-truoc-ma-tran-lua-dao-tren-khong-gian-mang-post906977.html) [S])

**Đã kiểm "đã có ai làm chưa"** (khoảng 33 lượt tìm và đọc):
- **Ở Việt Nam:** **không tìm thấy** (không có nghĩa là chắc chắn không có) ngân hàng hay ví nào cho người thân **duyệt hoặc nhận cảnh báo theo thời gian thực** khi bố mẹ chuyển tiền. Cũng chưa có quy định nào bắt buộc. Gần nhất là VNPAY Ví gia đình (2021): người giữ ví chính đặt hạn mức và xem chi tiêu của các thành viên, kể cả ông bà, nhưng không có bước duyệt; chưa rõ tính năng này còn hoạt động không ([Znews 02/04/2021](https://znews.vn/chi-tieu-thong-minh-thanh-toan-hien-dai-voi-vi-dien-tu-gia-dinh-post1194419.html) [S]). Agribank, BIDV, VietinBank, MB, VPBank NEO, Viettel Money, VNPT Money và ZaloPay **chưa được kiểm riêng từng app**. Ghi chú: [`family_approval_check.md`](research_notes/Mở%20rộng%20hướng%20ý%20tưởng%20MoMo%20Tech%20Contest/family_approval_check.md).
- **Phải nói thẳng trong slide** những gì MoMo đã có:
  - **Ví MoMo Gia Đình:** người giữ ví chính đặt hạn mức 500k–10tr, xem lịch sử, khoá được ví phụ. Nhưng ví phụ phải là ví mới, chưa liên kết ngân hàng, nên không phải ví thật của bố mẹ. Trang không mô tả bước duyệt từng giao dịch. ([momo.vn/vi-momo-gia-dinh](https://www.momo.vn/vi-momo-gia-dinh) [P], trang không ghi ngày)
  - **MoMo Nhà Mình:** chiều ngược lại, bố mẹ duyệt yêu cầu tiền của con. ([momo.vn/momo-nha-minh](https://www.momo.vn/momo-nha-minh) [P])
- **Ở nước ngoài:** Monzo Trusted Contacts ([Which?](https://www.which.co.uk/news/article/monzo-launches-trio-of-anti-fraud-tools-apcKC2k65mSl) [snip]) và Truecaller Family Protection ([TechCrunch 09/12/2025](https://www.techcrunch.com/2025/12/09/truecaller-now-lets-users-protect-households-from-scam-calls/) [snip]) đã có cơ chế tương tự.
- **Hỏi mục đích chuyển tiền không phải là điểm mới.** Ngân hàng Anh như Monzo và Starling đã hỏi. Cơ quan Thanh tra Tài chính Anh (FOS) ghi nhận nạn nhân thường **bị kẻ gian mớm sẵn câu trả lời** (ví dụ chọn mục đích "gia đình và bạn bè"), và câu hỏi trên màn hình "khó phát hiện bị mớm" ([quyết định FOS, ví dụ DRN-5778331](https://www.financial-ombudsman.org.uk/decision/DRN-5778331.pdf) [snip]).
- **Điểm khác cần bảo vệ là tổ hợp sau, ở Việt Nam:** câu trả lời của bố mẹ được **đối chiếu với danh sách gia đình và sổ giao dịch**, nên câu bị mớm như "chuyển cho con" sẽ lộ ra khi STK không phải của con. Sau đó trường hợp được **chuyển cho một người thân thật** kèm bản tóm tắt để hành động trong vài giây. Hạn mức, khoá ví hay câu hỏi mục đích thì Gia Đình, Monzo và Starling đã có, đừng nhận là điểm mới.

**Quy mô, ghi trung thực:**
- 14,2 triệu người từ 60 tuổi trở lên (dự báo của GSO [snip]). Các nguồn khác nhau cho các số khác nhau, nên không viết "16 triệu+ theo GSO".
- Không có số liệu tỷ lệ người cao tuổi trong tổng số nạn nhân.
- Ví MoMo giới hạn 30 triệu/ngày và 100 triệu/tháng ([P], trang Gia Đình), nên **không pitch "chặn lừa đảo tiền tỷ"**.

#### Lõi chống "GPT wrapper": LLM hỏi và hiểu, code quyết định

| Lớp | Nội dung | Thay LLM thì còn lại gì? |
|---|---|---|
| Kích hoạt (code) | Quy tắc rủi ro trên lệnh chuyển và sổ giao dịch mô phỏng | Còn |
| Hỏi và hiểu (LLM) | Đặt câu hỏi phù hợp, rút câu trả lời thành dữ liệu có cấu trúc, viết tóm tắt cho con | Thay được, và đo được |
| Đối chiếu (code) | Câu trả lời ↔ danh sách gia đình ↔ tên chủ STK (mô phỏng) ↔ lịch sử; luật cờ đỏ cứng | **Còn**: đây là tài sản của đội |
| Chính sách (code) | Giữ lệnh, hết giờ, nhả lệnh hoặc huỷ, tạo báo cáo | **Còn** |
| Eval (dữ liệu của đội) | Xem dưới | **Còn**: đây là bằng chứng chính |

Không dùng multi-agent. Mỗi lượt là 1 lần gọi LLM, trả lời bằng JSON.

#### Bộ eval

- **Dựng 3–4 bộ "gia đình mẫu" dùng chung.** Mỗi bộ gồm danh sách người thân kèm STK và sổ giao dịch 3 tháng. Mỗi kịch bản khi đó chỉ cần: lệnh chuyển, câu trả lời của bố mẹ cho bộ câu hỏi cố định, và **mức đúng mong đợi** (Xanh/Vàng/Đỏ).
- **Khoảng 50 kịch bản, STK và tên đều hư cấu.** Do người **không code** viết, giữ riêng 1/3 làm tập kín.
  - **30 ca lừa đảo:** công an hoặc toà án giả, cháu bị hack Zalo rồi "vay gấp", nhân viên ngân hàng giả "nâng hạn mức", điện lực giả dọa cắt điện, cập nhật BHXH/VNeID giả, đầu tư.
  - **Phần lớn ca lừa có câu trả lời đã bị mớm**, ví dụ bố mẹ nói "chuyển cho con".
  - **20 ca hợp lệ khó:** cháu đóng học phí thật, trả tiền chợ cho hàng xóm, chuyển cho con thật nhưng vào STK mới, tiền mừng cưới, đóng tiền điện thật.
- **Baseline:**
  1. LLM trơn chỉ nhận lệnh chuyển và câu trả lời.
  2. **LLM trơn nhận đủ sổ giao dịch và danh sách gia đình trong prompt, nhưng không có code chính sách.** Đây là baseline công bằng nhất.
  3. Chỉ luật, không dùng LLM.
  4. Hệ thống đầy đủ.
- **Metric:**
  - **Bỏ sót:** ca lừa bị xếp từ Vàng trở xuống.
  - **Báo động nhầm:** ca hợp lệ bị xếp Đỏ.
  - Độ nhất quán: mỗi ca chạy 3 lần.
  - Độ chính xác khi rút câu trả lời.
  - Độ trễ.
  - Tập kín ghi bằng **số đếm**, không ghi phần trăm.
- **Kỳ vọng phải nói thật:** baseline 2 có thể bắt được nhiều ca. Lợi thế cần chứng minh là hệ thống đầy đủ **ít bỏ sót ca bị mớm hơn**, **ổn định hơn** giữa các lần chạy, và **lý do kiểm chứng được** (chỉ rõ tín hiệu nào bật).
- **Tài nguyên phụ, không bắt buộc:** dataset tin nhắn lừa đảo tiếng Việt [`trannguyenthaituan/vietnamese_sms_dataset`](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset), giấy phép CC BY 4.0, 2.991 tin, có baseline SVM F1 93,4%. Dùng được nếu bố mẹ dán kèm tin nhắn của kẻ gian. **Bỏ bộ blocklist Chống Lừa Đảo:** bản mirror đã ngừng, file dữ liệu dừng từ 16/05/2024 và không có giấy phép.

#### Demo

- **Một trang, hai khung:** "Điện thoại của mẹ" (ví mô phỏng, chữ to) và "Điện thoại của con" (thông báo và bản tóm tắt). Một giám khảo tự đóng cả hai vai được.
- 6 kịch bản bấm một phát là chạy, và giám khảo được **tự gõ câu trả lời** trong vai người mẹ.
- Có nút **"tua nhanh thời gian"** để xem điều gì xảy ra sau 30 phút hoặc 24 giờ, vì không ai ngồi chờ được.
- Nếu giám khảo tự nhập người nhận mới, phần so tên chủ STK phải hiện **"không có dữ liệu"**, không được để trống lặng lẽ hay để LLM đoán.
- Có nhãn "Mô phỏng", dùng tên riêng của đội, không có logo hay giao diện MoMo. Không làm giọng nói; check-in bằng chữ là đủ.
- **Dữ liệu cá nhân:** không lưu gì. Ghi trong README rằng toàn bộ dữ liệu là giả lập (Điều 12.4). Muốn con xem giao dịch của bố mẹ cần bố mẹ đồng ý, vì có quy định bảo mật ngân hàng (NĐ 117/2018 [snip]). Đây là lý do tính năng phải do bố mẹ tự bật, và con chỉ thấy những giao dịch bị gắn cờ.
- **Ổn định đến 11/12:** đặt timeout, trần token, cache kịch bản mẫu (ghi rõ là cache), và trang báo lỗi tử tế.

### Hướng dự phòng: "Ví Ủy Quyền AI", tức làm Thông tư 53 dùng được thật

Dùng hướng này nếu tối nay phát hiện app đã có tính năng người thân duyệt giao dịch, hoặc phần lớn người được hỏi nói bố mẹ họ sẽ không bật.

- **Ý tưởng:** người dùng giao việc cho agent, ví dụ "trả tiền điện nhà bố mẹ, nạp 100k cho mẹ". Việc đi kèm một mandate gồm hạn mức, danh sách người nhận hoặc nhà cung cấp được phép, và thời hạn. Policy engine bằng code chặn mọi thứ nằm ngoài mandate: merchant chèn thêm món, đổi số điện thoại, biller giả.
- **Con số đo:** số giao dịch vượt mandate (mục tiêu 0), đo **cùng lúc** với tỷ lệ hoàn thành việc trong mandate. Baseline là cùng agent đó nhưng bỏ policy engine.
- **Điểm yếu, phải nói thẳng:**
  - TT 53/2026 (hiệu lực 15/11/2026) đã **bắt buộc** mandate cho mọi AI tự thanh toán: phạm vi, hạn mức, thời hạn, thu hồi, trần 100 triệu/ngày. Nguồn là bản tóm tắt của [LuatVietnam](https://luatvietnam.vn/legal-updates/circular-no-53-2026-tt-nhnn-ai-automated-payments-for-individual-customers-must-not-exceed-vnd-100-million-per-day-892-113479-article.html) [S]; cần đọc văn bản gốc trước khi trích.
  - Mandate là chuẩn chung của AP2, Visa và Mastercard.
  - Đã có tin (mới thấy trong snippet) rằng lãnh đạo AI của MoMo nói về agent mua vé qua chat.
- **Cách định vị nếu dùng:** "biến TT 53 thành trải nghiệm dùng được cho việc vặt trong gia đình ở VN", kèm kết quả đo trên các ca tấn công kiểu Việt Nam.

---

## 3. Các hướng đã loại, mỗi hướng một dòng

| Hướng | Lý do loại |
|---|---|
| Thẻ quyết định từ link + 3 agent (bản gốc) | Xem mục 1. |
| Trợ lý chuyển tiền đọc ngữ cảnh (đề xuất trước đó) | Người dùng mục tiêu (bạn) thấy bước dán chat là vô nghĩa. Bản không thêm bước thì chỉ còn một tin chứa STK, quá ít nội dung để AI có giá trị. "Dán chat để điền lệnh" thì MoMo và TPBank ChatPay đã làm. |
| Kiểm ngân sách trước khi mua | MoMo đã cảnh báo vượt ngân sách. Không có bằng chứng người dùng chịu khai thu nhập. |
| Trợ lý tiểu thương: chat → đơn → đối soát | MISA AVA, Sapo, Botcake, SePay, payOS và loa thông báo đã làm. |
| "Trung gian AI" giữ tiền (escrow) | MoMo "Mua sắm đảm bảo" có từ 12/2022 (tình trạng hiện tại chưa kiểm). Chợ Tốt đã dừng tính năng tương tự. MoMo có Bảo hiểm An toàn chuyển tiền từ 09/11/2026. |
| Hồ sơ vụ việc sau khi mất tiền | Chỉ soạn giấy tờ theo mẫu không chính thức, sau khi đã mất tiền. Có thể là phần mở rộng của hướng chọn: khi con bấm Từ chối thì tạo hồ sơ. |
| Mùa hiếu hỷ (thiệp cưới → tiền mừng) | Pain chủ yếu là chuyện kể, không có số đo khách quan. App Trung Quốc đã gợi ý số tiền mừng bằng AI. |
| Đòi bồi thường chuyến bay (TT 48/2026) | Ít xảy ra, không nộp đơn thật được, trùng với bảo hiểm trễ chuyến của MoMo. |
| Agent chuyến về quê dịp Tết | Pain mạnh nhưng MoMo Travel, Traveloka, Vexere đã có. |
| Sổ thuế cho hộ ≤ 1 tỷ, bảng kê chợ đầu mối | Hộ ≤ 1 tỷ gần như không phải nộp thuế. Phân khúc trên 1 tỷ thì MISA, Sapo, BIDV đã phủ. |
| Soi lãi thật của "góp ngày" | Bằng chứng từ 2024–25, sản phẩm chỉ dừng ở lời khuyên, và vướng quy định về tư vấn vay. |
| Copilot cho đội vận hành của MoMo | MoMo tự làm (MiMir, chatbot CSKH). Không có dữ liệu thật để demo. |

Chi tiết và nguồn: [`reports/Mở rộng hướng ý tưởng MoMo Tech Contest.md`](reports/Mở%20rộng%20hướng%20ý%20tưởng%20MoMo%20Tech%20Contest.md).

---

## 4. Kế hoạch: 3 ngày làm, 02/12 để dự phòng

Phân vai mẫu:
- **A:** backend, LLM, đối chiếu, chính sách.
- **B:** frontend hai khung, deploy.
- **C:** kịch bản và eval, viết **độc lập** với A; sau đó làm slide và video.

**Tối 28/11: các bài kiểm quyết định đi tiếp hay không**
1. Xác nhận đội đã đăng ký hợp lệ, và có nằm trong danh sách nhận AWS/Kiro không.
2. **Kiểm trong app MoMo (khoảng 30 phút):**
   - Ví Gia Đình: ví chính có nhận thông báo hoặc phải duyệt từng giao dịch của ví phụ không? Ví phụ cần một ví hoàn toàn mới nên có thể không tạo thử được tối nay; khi đó đọc FAQ trong app hoặc hỏi chat hỗ trợ của MoMo. Chụp màn hình lại.
   - Nhà Mình: có vai trò "ông bà" hay cơ chế duyệt nào khác không?
   - Moni: có tự chuyển tiền hoặc nạp tiền được không? Câu này để đánh giá hướng dự phòng.

   Nếu đã có tính năng duyệt từng giao dịch cho người thân → chuyển sang hướng dự phòng.
3. **Hỏi chính bố mẹ của các thành viên** (các bạn 18–23 tuổi nên bố mẹ thường chưa tới 60; đối tượng thật là **ông bà**). Hỏi với hai vai:
   - **Vai người con của ông bà:** "Nếu nhận được bản tóm tắt này, bố/mẹ có trả lời trong 10 phút không?" Cho xem bản nháp tin tóm tắt.
   - **Vai người sẽ bật tính năng:** "Ông bà có chịu bật không? Bố/mẹ có chịu bật cho chính mình sau này không?"
   
   Thêm 1–2 người quen có bố mẹ trên 60 tuổi.

   Nếu đa số nói bố mẹ sẽ không bật → chuyển sang hướng dự phòng.
4. **Thử model (khoảng 30 phút):** cho model hỏi đáp tiếng Việt với 5 câu trả lời kiểu người lớn tuổi (viết tắt, sai chính tả), xem có rút đúng dữ liệu không.

**29/11 (ngày 1): lõi chạy end-to-end**
- A: schema lệnh chuyển, sổ giao dịch và danh sách gia đình mô phỏng; quy tắc kích hoạt; 1 lượt LLM hỏi và rút dữ liệu; API.
- B: khung hai màn hình, deploy bản trống lên link public ngay trong ngày.
- C: viết khoảng 50 kịch bản và tách tập kín.
- **Mốc cuối ngày:** một lệnh bất thường bị giữ, bố mẹ được hỏi, con nhận được bản tóm tắt trên link public.

**30/11 (ngày 2): chính sách và eval**
- A: đối chiếu và luật cờ đỏ; chính sách hết giờ, nhả lệnh, huỷ; báo cáo lừa đảo; script chạy eval với 4 baseline.
- B: các nút Duyệt / Từ chối / Gọi mẹ ngay; 6 kịch bản một chạm; hiển thị tốt trên điện thoại.
- C: chạy eval trên tập phát triển, ghi các ca sai cho A sửa, lên dàn ý slide.

**01/12 (ngày 3): ổn định, đóng băng tính năng, làm xong tài liệu**
- Sửa lỗi, rồi **chạy tập kín đúng một lần** và ghi số thật, kể cả khi kết quả xấu.
- Làm cho ổn định: timeout, cache, trang lỗi. Nhờ 2–3 người ngoài đội dùng thử.
- **Không thêm tính năng sau 18:00.**
- **C làm tài liệu:**
  - Slide tối đa 10 trang:
    1. Vấn đề: công an giả là kiểu lừa số 1, nạn nhân bị cô lập.
    2. Vì sao làm bây giờ: đề xuất của đại biểu Quốc hội, công văn 6190, nhận lương hưu qua ví.
    3. Demo.
    4. Kiến trúc "LLM hỏi, code quyết định".
    5. **Bảng eval.**
    6. So sánh với Ví Gia Đình, Nhà Mình, Monzo.
    7. Quy mô và giới hạn.
    8. Quyền tự quyết của bố mẹ và dữ liệu cá nhân.
  - Hướng dẫn 1 trang A4.
  - Video dưới 3 phút.
  - README: nguồn dữ liệu, không lưu dữ liệu, Tài sản có sẵn, công cụ AI đã dùng.

**02/12: dự phòng.** Chỉ sửa lỗi và chỉnh tài liệu, không thêm tính năng.

**03/12:** nộp trước 12:00. Sau thời điểm này không sửa link đang chạy (Điều 31.4).

**Điều kiện dừng khi có kết quả eval:** nếu hệ thống đầy đủ không hơn baseline 2 ở ít nhất một điểm (ít bỏ sót ca bị mớm, ít giữ nhầm, ổn định hơn), thì **không nói là phát hiện tốt hơn**. Khi đó, pitch dựa vào cơ chế có người thân tham gia và hành động giữ hoặc nhả lệnh, kèm số đo thật và các giới hạn.

---

## 5. Câu hỏi đội cần trả lời

1. Đội đã đăng ký thành công chưa? Có nhận AWS/Kiro không (để chọn Bedrock hay API khác)?
2. Kết quả kiểm trong app và kết quả hỏi 3–5 người: đi hướng chọn hay hướng dự phòng?
3. Dùng model nào (cần tiếng Việt tốt, có JSON hoặc tool use)? Trần chi phí API đến 11/12 là bao nhiêu?
4. Có dùng lại code cũ không? Nếu có thì khai trong mục Tài sản có sẵn.
5. Tên sản phẩm: tự đặt, không dùng thương hiệu MoMo.

---

## 6. Độ tin cậy của chính file này

- **Chắc:**
  - Ý tưởng gốc đặt sai đầu vào.
  - Các hướng ở mục 3 đều đã có người làm, hoặc thiếu bằng chứng.
  - Ràng buộc kỹ thuật: Shopee và TikTok chặn đọc tự động, sandbox MoMo cần app Test, blocklist không dùng được.
- **Chưa chắc:**
  - Khoảng trống của hướng chọn mới kiểm qua tìm kiếm, chưa kiểm trong app. Hai bài kiểm tối nay để giải quyết việc này.
  - Nhu cầu thật của bố mẹ và con: chưa phỏng vấn ai.
  - Số liệu GSO và tình trạng MoMo nhận lương hưu mới thấy qua snippet.
- Số của MoMo phần lớn là tự công bố và còn mâu thuẫn nhau. Trích thì phải ghi nguồn.
- Báo cáo vòng 1 vẫn còn ghi sai ngày cập nhật của bộ blocklist (30/10/2026). Ngày đúng là 16/05/2024, xem báo cáo vòng 2.
- Hai bước kiểm cuối (mandate cho agent, cơ chế người thân duyệt giao dịch) xong sau khi báo cáo vòng 2 được viết. Xem trực tiếp: [`agent_mandate_wallet_check.md`](research_notes/Mở%20rộng%20hướng%20ý%20tưởng%20MoMo%20Tech%20Contest/agent_mandate_wallet_check.md) và [`family_approval_check.md`](research_notes/Mở%20rộng%20hướng%20ý%20tưởng%20MoMo%20Tech%20Contest/family_approval_check.md).
