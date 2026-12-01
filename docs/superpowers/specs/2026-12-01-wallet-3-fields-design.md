# Ví của tôi: 3 ô bắt buộc (thiết kế ngắn, 01/12)

## Vì sao
Form "Ví của tôi" có khoảng 14 ô (thu nhập, ngày lương, số dư, tới 6 hóa đơn × 3 ô, trả sau, mục tiêu 4 ô, Nâng cao) và
mở ra đã điền sẵn số của một hồ sơ mẫu. Khoa: nhập nhiều quá, người dùng khó chịu.

## Mục tiêu / không làm / không được xảy ra
- Mục tiêu: mở modal thấy đúng 3 ô: Thu nhập mỗi tháng, Số dư hiện có, Ngày nhận lương; lưu được ngay.
- Không làm: đổi engine hay API (WalletIn giữ nguyên), nhập bằng lời trong chat.
- Không được: lưu số người dùng không thấy mà không nói ra; ví đã lưu trước đây mở lên bị mất chi tiết.

## Cách đã chọn (A, Khoa duyệt) và điều mình tự quyết
- Ba ô bắt buộc ở trên. Mọi ô khác nằm trong "Thêm chi tiết (không bắt buộc)", thu gọn sẵn: khoản sắp phải trả
  (dòng hóa đơn như hiện nay), trả sau đến hạn, mục tiêu tiết kiệm, đã chi cho sở thích, hạn mức nhóm, và
  "Điền nhanh theo hồ sơ mẫu" (chỉ điền các ô đang hiện, không còn tự điền sẵn khi mở).
- Ví mới: không hóa đơn, không trả sau, đã chi 0.
- **Mình tự quyết (cần Khoa xem):** engine bắt buộc có "góp mỗi tháng" ≥ 1, và một mục tiêu 1đ/tháng làm phép tính
  "mục tiêu bị lùi" vô nghĩa. Mặc định: mục tiêu "Quỹ dự phòng", góp mỗi tháng = 10% thu nhập (làm tròn nghìn), cần =
  3 tháng thu nhập, đã có 0. Con số này luôn được nói ra (xem dưới).
- Dưới "Tiền rảnh" trong modal hiện dòng giả định khi người dùng chưa mở chi tiết, ví dụ: "Đang giả định: chưa có khoản
  nào phải trả trước ngày lương, để dành 1.120.000đ/tháng (10% thu nhập). Mở Thêm chi tiết để sửa."
- Ví đã lưu có chi tiết (hóa đơn, mục tiêu khác mặc định): mở lên thì "Thêm chi tiết" tự mở, giữ nguyên số.

## Kiểm
`web/e2e/ui_checks.py`: mở "Ví của tôi" thấy đúng 3 ô (các ô chi tiết ẩn), nhập 3 số, Lưu, thanh bên hiện số dư, dòng
giả định có "10% thu nhập"; ví cũ có hóa đơn mở lên thấy chi tiết. tsc/eslint sạch; engine không đổi.
