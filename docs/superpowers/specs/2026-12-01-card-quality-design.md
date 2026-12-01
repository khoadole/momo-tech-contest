# Card quality: stale prices, display names, single seller (thiết kế ngắn, 01/12, Khoa duyệt trong chat)

## Vì sao
Ba lỗi thấy trong câu trả lời thật ngày 01/12:
- WF-1000XM5: "giá tốt nhất" là Tiki Trading 4.482.000đ đọc ngày 29/11 (máy 84 bị Tiki chặn, không đọc lại được),
  thấp hơn mặt bằng 32%, trong khi card ghi "dữ liệu lúc 20:06 01/12".
- Tên trên card và trong danh sách mẫu thay thế là chuỗi không dấu, bị cắt: "tai nghe bluetooth khong day goojodoq j237 tws 5 3 ipx5 micr".
- RTX 5090: một tin bán duy nhất 437.966.000đ được gọi là "giá tốt nhất ở nơi bán chính hãng"; với 1 tin, giá giữa chính là giá đó nên bước giá luôn đạt.

## Mục tiêu / không làm / không được xảy ra
- Mục tiêu: không kết luận "Mua ngay" trên giá cũ hay trên giá chưa đối chiếu được; người dùng thấy tên sản phẩm có dấu, gọn.
- Không làm: đọc Tiki trực tiếp (máy bị chặn; việc của service giá), so với giá tham chiếu ngoài, cờ hàng xuyên biên giới
  (service chưa trả vị trí người bán).
- Không được: khi tắt giá trực tiếp (chỉ có dữ liệu 29/11) mọi card thành "Cần kiểm thêm"; bấm một mẫu thay thế mở nhầm sản phẩm.

## Cách đã chọn
**Giá cũ (2):** `PRICE_MAX_AGE_H = 24` (constants.py). Một tin bán có `fetched_at` cũ hơn 24 giờ là "giá cũ" — chỉ khi
trong các tin khớp (sau khi loại tin giá bất thường) có ít nhất một tin mới hơn mốc đó ở nơi bán **cùng mức tin cậy hoặc cao
hơn** tin đó (Khoa chọn 01/12: một shop vô danh vừa đọc giá không làm giá Tiki chính hãng thành "cũ"; tắt giá trực tiếp thì
không đổi gì). Dòng nguồn trên card vẫn ghi tuổi thật của từng nguồn. Giá cũ được xử lý như giá chưa
xác nhận đã có (`price_is_reference`): được hiện, nhưng giá mới đọc trong cùng nhóm nơi bán thắng khi chỉ đắt hơn tối đa
OTHER_SHOP_SAVING; nếu giá được chọn vẫn là giá cũ thì bước giá "cần xem" ("giá … đọc lúc HH:MM DD/MM, chưa đọc lại"),
`price_ok` sai, `card.missing` có một dòng, và card không ra "Mua ngay". Nguồn trong `live.merge` có tin cũ hơn 24 giờ thì
trạng thái "stale" kèm `stale_from` (web đã hiện "(bản lúc …)").
**Tên hiển thị (3):** `shop.display_name(name) -> str`: bỏ phần trong [..], 【..】, (..), cụm "hàng chính hãng"/"chính hãng"
ở cuối, gộp khoảng trắng, cắt ≤ 60 ký tự ở ranh giới từ (thêm "…" khi cắt), giữ dấu. Card có trường `display` (từ tên tin
được chọn), mỗi mẫu thay thế có `display`; `room._ask_model` dùng chung hàm này. Web hiện `display` (dự phòng `query`);
bấm một mẫu vẫn gửi `query` như cũ để luôn mở đúng sản phẩm.
**Một nơi bán (4):** ít hơn 2 nơi bán khác nhau trong các tin khớp (shop chưa rõ tên tính theo link, như `price_step`) thì bước
giá "cần xem" ("Chỉ thấy 1 nơi bán khớp đúng sản phẩm, chưa đối chiếu được giá với nơi khác."), `price_ok` sai, `card.missing`
có một dòng; lời mở đầu không gọi là "giá tốt nhất".

## Kiểm
Mỗi mục một test dựng lại đúng ca thật (WF-1000XM5 có tin Tiki cũ + tin Shopee mới; một tin 437.966.000đ; tên Goojodoq),
cộng test "tắt giá trực tiếp thì card dữ liệu cũ không đổi". Bộ test hiện có (490) phải xanh.
