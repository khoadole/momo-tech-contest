# Dataset: giá + review cho ~150 mẫu sản phẩm (crawl 29/11/2026)

Dùng **nội bộ** cho fixtures demo và eval (ghép sản phẩm, chấm review). Không phát tán lại dữ liệu thô.

| File | Nội dung |
|---|---|
| `products.txt` | 150 truy vấn hạt giống, 10 ngành hàng (`category|query`) |
| `crawl.py` | crawl lịch sự (1 luồng/host, delay cố định, dừng khi bị chặn) + `normalize` |
| `offers.jsonl` | 6.779 offer (4.569 khớp truy vấn theo bộ lọc token, `relevant`) |
| `reviews.jsonl` | 3.770 review Tiki của 172 sản phẩm |
| `raw/` | phản hồi gốc (không commit, xem `.gitignore`) |

**Nguồn và căn cứ** (khai trong README nộp bài, Điều 12.4):
- Tiki: `api/v2/products?q=` và `api/v2/reviews` — không bị robots.txt cấm; review không chứa thông tin định danh ngoài id tài khoản.
- Nguyễn Kim: trang `/search?query=` (robots `Allow: /`).
- websosanh: `/s/<q>` (robots cho phép; dấu `+`). **Giá chỉ để tham khảo**: đo 29/11 lệch +0,5–1tr so với trang bán lẻ cùng giờ. Offer `shopee.vn` ở đây là nguồn duy nhất có giá Shopee.
- Không dùng: Lazada (captcha x5sec), GearVN (robots chặn bot AI), Shopee/TikTok (chặn).

**Giới hạn:** `relevant` là bộ lọc thô (≥70% token truy vấn + loại phụ kiện), còn lẫn máy cũ, xách tay, bản khác dung lượng — đó chính là việc agent gợi ý phải xử lý. Nhãn: xem mục bên dưới.

Chạy lại: `python3 -I crawl.py products.txt raw && python3 -I crawl.py normalize raw .`

## Nhãn (`labeling/`, gán 29/11/2026)

5 subagent LLM gán độc lập → mục < 4/5 đồng thuận vào vòng thảo luận (xem phiếu + lý do, bỏ phiếu lại) → đa số ≥ 3/5; không có đa số thì người điều phối quyết (không có mục nào phải quyết).

| File | Nhãn | Phân bố | Đồng thuận 5/5 |
|---|---|---|---|
| `pairs_labeled.jsonl` (150 cặp offer, nghiêng về ca khó) | SAME / VARIANT / DIFFERENT / UNSURE | 30 / 33 / 74 / 13 | 146/150 |
| `reviews_labeled.jsonl` (150 review Tiki, lấy mẫu theo tầng) | TRUSTED_INFORMATIVE / LOW_INFO / SUSPICIOUS | 67 / 81 / 2 | 142/150 |

Mỗi dòng có: nhãn, `agreement`, `votes`, lý do của 5 người gán, `decided_in`, `coordinator_note`; cặp có thêm `price_ratio_b_over_a`, `price_outlier` (<0,5× hoặc >1,6×).

**Giới hạn — đọc trước khi trích số:**
- Người gán là cùng một họ model LLM → lỗi có tương quan; đồng thuận cao ≠ đúng. Nên cho 1 người trong đội kiểm tay ~30 mục ngẫu nhiên trước khi công bố số trong slide.
- Mẫu cặp **cố ý nghiêng về ca khó** (cũ, xách tay, lệch dung lượng, lệch giá) → tỷ lệ nhãn không phản ánh phân bố thật.
- Tập review **gần như không có spam** (2/150 SUSPICIOUS) và 0 ca lệch sao-nội dung → dùng tốt cho trọng số "nhiều thông tin vs ít thông tin", **yếu** cho đo phát hiện spam. Cần bổ sung có chủ đích: review tuyển "trả công 500k/đơn" của Tiki iPhone 17 Pro Max (product 278628866, đã thấy ở research ngày 29/11) và ca lệch như "nồi bị lỗi, nấu cơm k chín" 5★ (product 120998519 trong `reviews.jsonl`).
