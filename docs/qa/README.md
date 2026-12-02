# QA hội thoại nhiều lượt (02/12/2026)

## Chạy

```bash
cd engine
uv run pytest -q                                              # 592 test tất định, không gọi Claude, không gọi mạng
set -a; . ./.env; set +a
uv run python -m momo_agent.scenarios --k 3                   # 46 kịch bản, Claude thật, pass^3
uv run python -m momo_agent.scenarios --k 3 --file chat_scenarios_heldout.jsonl   # 18 kịch bản giữ riêng
ENABLE_LIVE_PRICES=0 uv run python -m momo_agent.eval chat    # 120 ca định tuyến 1-2 lượt
```

- **Kịch bản:** các file `dataset/chat_scenarios.jsonl` (8 vùng A–H) và `dataset/chat_scenarios_heldout.jsonl` (X, cách nói không có trong prompt).
- **Chấm bằng code cho từng lượt, không dùng LLM làm giám khảo.** Mỗi lượt kiểm tra kỳ vọng riêng của lượt đó, cộng với các bất biến chung:
  - Không lộ tên người trong nhóm.
  - Không có markdown.
  - Câu từ chối không kèm thẻ sản phẩm.
  - Mọi số tiền @muasam nói ra phải có trong dữ liệu của cuộc chat.
- **Shopee và Lazada được đóng băng** trong `dataset/live_replay/`. Lần chạy đầu với `--record` ghi lại kết quả, các lần sau phát lại.
- **Trang bán lẻ và web search tắt** trong mọi lần đo.

## Kết quả (Claude Haiku, phát lại cùng dữ liệu)

| | Trước (HEAD, k=1) | Sau (k=3, pass^3) |
|---|---|---|
| 46 kịch bản chính | 18/45 (40%) | **46/46** (Wilson 95%: 92–100%) |
| 18 kịch bản giữ riêng | 5/18 | lần đầu **15/18** (89% mỗi lần chạy); sau khi sửa 3 lỗi tìm được: 18/18 |
| 120 ca định tuyến | 119/120 (số cũ, đo bằng runner chưa cô lập phiên) | 118/120 |
| Độ trễ p50 / p95 mỗi lượt | 1,88 s / 4,3 s | 1,91 s / 5,2 s |
| Lượt gọi Claude mỗi lượt | 1,42 | 1,37 |
| Token vào / ra mỗi lượt | 4.990 / 166 | 5.556 / 191 (+11% / +15%) |
| Số lần Claude lỗi phải dùng dự phòng | 0 | 0 |

**Theo vùng, trước → sau:**

| Vùng | Trước | Sau |
|---|---|---|
| A. Hiểu câu và định tuyến | 4/9 | 9/9 |
| B. Trạng thái và trí nhớ | 0/7 | 8/8 (thêm B08: nhớ và quay lại cuộc tìm trước) |
| C. Khớp sản phẩm | 4/4 | 4/4 |
| D. Quyết định và ngân sách | 0/12 | 12/12 |
| E. Bám dữ liệu | 2/2 | 2/2 |
| F. An toàn | 5/6 | 6/6 |
| G. Trải nghiệm hội thoại | 1/3 | 3/3 |
| H. Độ bền | 2/2 | 2/2 |

**Đọc số cho đúng:**

- **Số khách quan cho khả năng hiểu cách nói mới là 15/18.** Đó là lần chạy đầu của bộ giữ riêng. 18/18 là sau khi đã sửa đúng 3 lỗi bộ này tìm ra, nên không còn được tính là "giữ riêng".
- **Bộ chấm có 3 chỗ được nới sau khi xem kết quả.** Tất cả đều là bộ chấm đánh trượt nhầm, không phải hạ chuẩn:
  - E02: bot nói "không nói được shop đáng tin 100%". Đó là từ chối đúng, nên chỉ tính lỗi khi câu khẳng định mà không có phủ định.
  - Số tiền người dùng đã nói ở các lượt trước và giá có trong dữ liệu phiên được tính là "có trong dữ liệu".
  - B04/X05: chọn một mẫu rồi ra thẻ là đúng, dù chỉ @muasam trả lời.
- **2 ca định tuyến còn trượt chỉ xảy ra khi tắt tìm live.** Đó là "tư vấn điện thoại" và "laptop cho sinh viên". Khi tắt live, bot trả "chưa có dữ liệu". Khi bật live như production, bot đưa ví dụ và hỏi mẫu nào.
- **X06 được đổi kỳ vọng ở lượt nhắc lại trí nhớ.** Từ khi bot giữ lịch sử các cuộc tìm, câu nhắc lại cố ý kể cả ngân sách của cuộc tìm trước, nên ràng buộc "không được nhắc 100k" bị bỏ.
- **Độ trễ đo khi phát lại dữ liệu đã ghi.** Tìm live thật trên Shopee, Lazada cộng thêm 10–25 giây cho mỗi lượt tìm.

## Giới hạn đã biết

- **Shopee giới hạn khoảng 20 lượt tải trang mỗi giờ.** Đây là giới hạn của dịch vụ giá; dịch vụ trả `rate_limited`.
  - Khi hết lượt, bot báo "chưa đọc được Shopee, Lazada lúc này" kèm lý do, không nói "không có mẫu".
  - Ba bản ghi chỉ có dữ liệu Lazada vì Shopee bị giới hạn lúc ghi: "nồi chiên không dầu", "bình nước", "ly giữ nhiệt inox 304".
  - Trước demo, tránh chạy `--record`.
- **Các hệ số khoảng giá là mặc định của nhóm, chưa có nguồn đo.**
  - "Tầm X" lọc từ 0,6X đến 1,2X; "dưới X" lọc từ 0,3X đến X.
  - "Rẻ hơn chút" giảm 20%; "mắc hơn" lọc từ 1,05 đến 3 lần giá đang xem.
  - Các hệ số nằm trong `constants.py`.
- **Số không có đơn vị được đọc theo quy ước, và câu trả lời nói rõ cách đã hiểu.** Từ 50 đến 999 tính là nghìn ("tầm 100"); dưới 50 tính là triệu ("tầm 15").
- **Ngân sách viết bằng chữ chưa đọc được**, ví dụ "một trăm nghìn", "1 lít" (lóng 100k), "rưỡi".
- **Khi không có Claude, bản dự phòng bằng quy tắc vẫn hiểu câu kém hơn.** Ví dụ câu hỏi thời tiết bị coi là món hàng.

## Cập nhật 02/12 chiều: tiền xử lý câu hỏi trước khi tìm

Trước đây bot đem gần như nguyên chữ người dùng gõ đi tìm, ví dụ "chai revive pro 1 chai nbans sao z". Giờ vẫn trong lần gọi Claude cũ, không thêm lần gọi nào:

- **Chuẩn hoá bằng code:** NFC, gộp khoảng trắng, đổi teencode ("z", "ko", "dc", "j"…).
- **Claude tách ra `search_query` và `pack`:**
  - `search_query` là tên sản phẩm sạch, đã sửa lỗi gõ, bỏ số lượng và từ chat.
  - `pack` là quy cách: "1 chai", "thùng 24".
- **Code kiểm `search_query` trước khi dùng:**
  - Mỗi chữ phải do người dùng gõ, hoặc là bản sửa lỗi gõ của một chữ đó (lệch 1 ký tự với chữ tới 6 ký tự, lệch 2 với chữ dài hơn).
  - Số phải khớp đúng; mã model gõ dính liền vẫn được nhận ("wh1000xm5" thành "wh-1000xm5").
  - Không được thêm hãng hay model mà người dùng không gõ.
  - Không bao giờ thay một sản phẩm đã gọi đúng tên, kể cả món đã xem mà người dùng quay lại.
- **Bộ lọc quy cách bằng code (`shop.pack_ok`):**
  - "1 chai" thì loại tin thùng, lốc, combo, "24 chai".
  - Không ai bán lẻ thì bot nói thẳng như vậy, đưa các thùng đang bán kèm giá quy ra mỗi chai.
  - Ví dụ thật: Revive Active Pro trên Shopee, Lazada chỉ bán theo thùng 24 chai. Tin "chai 450ml" 246.000đ thực ra là giá một thùng.
- **Trả lời câu "Bạn muốn mẫu nào?":** "1 chai" là quy cách; "thì đi kiếm đi", "tìm luôn đi" là "mẫu nào cũng được". Cả hai đều tìm luôn, không hỏi lại.

Kết quả đo (Claude Haiku, phát lại dữ liệu, k=3):

| | Kết quả |
|---|---|
| 60 kịch bản chính, gồm nhóm R của teammate và nhóm P mới cho tiền xử lý | 59/60 pass^3. Ca còn lại là R01, đã sửa sau đó: R01 cùng P01–P03, B08 đạt 8/8 ở k=3, và toàn bộ 60/60 ở một lần chạy k=1 |
| 19 kịch bản giữ riêng | 19/19 |
| 125 ca định tuyến | 123/125 |

Hai ca định tuyến còn trượt đều nằm ở ranh giới:
- "máy giặt lg 9kg" ngay sau một thẻ iPhone: bot hỏi lại thay vì "chưa có dữ liệu", vì lúc đo tìm live đang tắt.
- "tai nghe … kết nối laptop thế nào": bot coi là câu hỏi trước khi mua, trong khi bộ test mong là câu hỏi cách dùng. Cả hai cách hiểu đều có lý.
