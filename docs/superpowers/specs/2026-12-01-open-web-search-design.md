# Tìm web mở, chỉ lấy nơi bán uy tín theo nhóm hàng (thiết kế ngắn)

Trạng thái: Khuy duyệt hướng và 4 điểm thiết kế trong chat ngày 2026-12-01 (17:05 và 17:15). Danh sách nơi bán uy tín đang được review offline, chưa xong. Code chưa viết.

## Vì sao

Bot mua sắm hiện chỉ có giá cho 150 món đã cào ngày 29/11, cộng Shopee, Lazada (price service) và trang 6-7 chuỗi điện máy. Với món ngoài danh sách, nhất là món không phải đồ công nghệ (ví dụ "Nước tẩy trang bí đao Cocoon 500ml"), bot gần như không có nơi bán nào khác để so. Lời Khuy (01/12): chỉ Shopee, Lazada thì "sao đủ chất lượng được"; muốn tìm giá ở nhiều nơi như khi tự tìm trên Google, rồi vào trang xem mô tả, đánh giá và chính sách bảo hành.

## Mục tiêu, không làm, phản mục tiêu

- **Mục tiêu:** với món người dùng hỏi, tìm trên web mở, giữ các trang của nơi bán uy tín đúng nhóm hàng, đọc giá, mô tả (để kiểm đúng biến thể), đánh giá và bảo hành trên chính trang đó.
- **Không làm:** đọc trang kết quả của Google (Google chặn máy 84 lần tìm đầu tiên, 01/12 ~15:34); đổi IP, giải captcha tự động; lấy giá Shopee, Lazada, Tiki từ kết quả tìm (các sàn này đi đường khác); tìm "mẫu rẻ hơn" trên web (việc riêng).
- **Phản mục tiêu** (chạy được vẫn coi là hỏng): thẻ hiện giá của một nơi bán chưa review; thẻ hiện con số không có trên trang (bài học 29/11: giá lấy từ đoạn tóm tắt kết quả tìm giữ được 0 giá kiểm được); chi phí tìm tăng vọt vì lỡ chạy bằng model đắt.

## Ràng buộc

- Hạn nộp 03/12/2026.
- Quyết định đã có của Khuy: app coi là phi thương mại; điều khoản cấm bot hay cào dữ liệu thì không dùng; không dùng trang so giá; đọc robots.txt trước khi mở trang.
- Chi phí search của Claude API: 10 USD cho 1.000 lần tìm cộng token (theo tài liệu Anthropic đọc 01/12, ghi trong `retail/websearch.py`). Phí lần tìm lớn hơn phí token khi dùng Haiku.

## Các cách đã cân nhắc

- **A. Danh sách nơi bán theo nhóm hàng:** chỉ tìm trong các tên miền đã review. Chắc chắn, minh bạch, nhưng chỉ thấy nơi đã có trong danh sách.
- **B. Web mở:** lấy nơi nào tìm thấy. Phủ rộng, nhưng lẫn shop lạ, trang nhái, điều khoản không rõ.
- **C. Claude tự đọc trang và báo giá:** dễ viết nhất, chậm và tốn nhất, con số khó kiểm.
- **Khuy chọn A+B (01/12 17:05):** tìm trên web mở, trong k kết quả đầu chỉ giữ link có tên miền nằm trong danh sách nơi bán uy tín của đúng nhóm hàng. Danh sách do Claude review và chấm offline, lưu theo nhóm hàng. C bị loại vì con số do Claude báo không kiểm được.

## Thiết kế (Khuy đã duyệt)

1. **Công cụ tìm:** search của Claude API (`web_search_20250305`; Haiku 5.5 không nhận bản `20260209`), không đặt `allowed_domains`, lấy k = 10 kết quả đầu theo thứ tự. Model tìm cố định là model rẻ: biến mới `WEB_SEARCH_MODEL`, mặc định `claude-haiku-5-5`, tách khỏi `CLAUDE_MODEL` của phần chat (Khuy 01/12: "phần search này dùng model rẻ thôi"). Hiện `websearch.py` dùng `CLAUDE_MODEL`, mặc định trong code là `claude-opus-5-5`.
2. **Lọc:** chỉ giữ link có tên miền thuộc danh sách của nhóm hàng đó với verdict `use_for_price`; nhóm đồ công nghệ dùng thêm các chuỗi đang bật trong `retail/retailers.json`. Sau đó code tự mở trang (robots.txt, `PoliteFetcher`) và đọc giá, tên và mô tả để kiểm đúng biến thể, bảo hành, điểm đánh giá nếu trang khai. Claude không bao giờ báo giá.
3. **Tên miền lạ trong top-k:** không dùng cho giá; ghi vào hàng đợi "chờ review" (tên miền, nhóm hàng, câu tìm, thời điểm, số lần gặp) để lần review offline sau xét. File này nằm ngoài thư mục repo để không làm bẩn git trên máy 84.
4. **Shopee, Lazada:** vẫn qua price service, không đổi.
5. **Nhóm hàng của món ngoài 150 món:** Claude xếp món vào 1 trong 10 nhóm (`phone, audio, computer, accessory, gaming, home, beauty, health, fashion, grocery`) hoặc `other`, ngay trong lượt hiểu câu hỏi sẵn có (`INTENT_SCHEMA` trong `prompts.py`, thêm trường `category`), không tốn thêm lượt gọi.

## Dữ liệu nơi bán uy tín

`dataset/seller_review/<nhóm>.json` và `README.md`, do một subagent Claude review offline ngày 01/12 (bậc A/B/C mở rộng từ note 29/11 "web uy tín đồ công nghệ"; Claude đề xuất, chưa duyệt). Mỗi nơi bán có pháp nhân, bằng chứng hãng liệt kê, robots.txt, điều khoản, mẫu trang có giá máy đọc được, link chính sách bảo hành, mỗi điều kèm link và câu trích. Claude soát lại một mẫu câu trích trước khi engine dùng.

## Để người viết code quyết (lựa chọn của Claude, chưa ai duyệt)

- `max_uses` của lần tìm: 1 (mỗi lần tìm thêm là 0,01 USD); nâng lên 2 chỉ khi đo thấy 1 lần không đủ.
- Món xếp `other` hoặc chưa xếp được nhóm: giữ như hiện nay, chỉ tìm trong các chuỗi điện máy đã bật.
- Món không phải đồ công nghệ (mỹ phẩm, sức khoẻ, tạp hoá, thời trang) thường không có số model. Luật hiện tại bỏ qua trang chuỗi và hỏi lại tên mẫu khi không có số model, nên các món này sẽ không bao giờ được tìm. Đề xuất: với 4 nhóm này, bỏ yêu cầu số model, thay bằng luật "cùng sản phẩm" chặt: mọi chữ trong tên người dùng gõ phải có trong tên trên trang, cùng dung tích, không phải combo. Chờ Khuy xác nhận.
- Bộ đọc trang cho nơi bán mới: ưu tiên JSON-LD Product/Offer; nơi bán không có JSON-LD thì chưa đọc giá.
- Giữ cache 24 giờ và trần số lần gọi mỗi giờ như `websearch.py` hiện có.

## Đo thử 01/12 ~17:30 (máy 84, Haiku 5.5, 6 câu thật, mỗi câu 1 lần tìm)

- **Tìm web mở:** 4,4-6,5 giây một câu, tổng 0,073 USD cho 6 câu (khoảng 0,012 USD một câu, phần lớn là phí lần tìm). Mỹ phẩm, tạp hoá, mẹ và bé, dầu gội ra đúng trang của các chuỗi lớn (Long Châu, Pharmacity, Hasaki, Guardian, Watsons, Con Cưng, AVAKids, Co.op Online). Điện thoại ra Di Động Việt, FPT Shop, CellphoneS. Giày Nike ra lẫn blog và Wikipedia: thời trang yếu.
- **Đọc giá trên trang** (bộ đọc JSON-LD hiện có, 3 trang Cocoon bí đao 500ml): Pharmacity đọc được 240.000đ còn hàng, điểm 4,4; Hasaki có Product và điểm 5,0 trên 57 đánh giá nhưng giá không hiện trong chữ của trang nên không lấy; Long Châu không có JSON-LD Product. Tức 1/3 trang ra giá bằng bộ đọc chung.
- **Câu Cocoon của Khuy** vẫn khớp vào món chung "nuoc tay trang cocoon" trong 150 món, nên kế hoạch phải xử lý cả món trong danh sách (Task 5).

## Còn phải kiểm

- Tỉ lệ trang nơi bán đọc được giá trên nhiều món hơn (đo ở Task 8).
- Bật trên web 3200 cần `ENABLE_WEB_SEARCH=1` và khởi động lại engine trong thư mục của Khoa: hỏi Khuy lúc đó.
