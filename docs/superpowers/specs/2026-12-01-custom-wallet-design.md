# Ví của tôi: người dùng tự nhập số liệu ví (thiết kế ngắn, 01/12)

## Vì sao
@taichinh chỉ kiểm được 3 hồ sơ dựng sẵn (sinh viên, nhân viên mới, gia đình trẻ), nên câu "món này có hợp với ví
*của bạn* không" chưa đúng với người dùng thật. Bước đầu: người dùng tự nhập số liệu của mình trong một modal.

## Mục tiêu / không làm / không được xảy ra
- Mục tiêu: người dùng nhập thu nhập, ngày lương, số dư, hóa đơn, trả sau đến hạn, mục tiêu tiết kiệm; mọi phép kiểm
  ví và lời @taichinh dùng số đó. Ba hồ sơ mẫu vẫn còn để demo nhanh.
- Không làm (lần này): nhập bằng lời trong chat, đồng bộ giữa máy, lấy số từ tài khoản MoMo.
- Không được: server lưu số liệu ví; số vô lý (âm, ngày lương 40) làm hỏng lượt chat; hồ sơ mẫu chạy khác trước.

## Cách đã chọn (A) và các cách đã cân nhắc
- **A (chọn):** modal "Ví của tôi", số liệu nằm trong `localStorage` của trình duyệt, gửi kèm mỗi câu chat; engine kiểm
  giới hạn rồi dựng `Profile` tạm cho lượt đó, không lưu. Riêng tư nhất, không cần tài khoản.
- B: lưu trên server theo `user_id`: đổi máy vẫn còn, nhưng server giữ số liệu tài chính mà không có đăng nhập.
- C: nhập bằng lời trong chat: tự nhiên nhưng dễ hiểu sai số; để làm thêm sau A.

## Thiết kế
**Web (`page.tsx`)**
- Modal ví: thêm thẻ thứ tư "Ví của tôi" cạnh 3 hồ sơ. Chưa nhập thì thẻ ghi "Tự nhập"; bấm vào mở modal "Ví của tôi"
  (cùng component `Modal` dùng `<dialog>`). Đã nhập thì có nút "Sửa".
- Modal "Ví của tôi": nút "Bắt đầu từ mẫu" (điền sẵn từ một hồ sơ mẫu), rồi các ô:
  thu nhập mỗi tháng, ngày nhận lương, số dư hiện có; hóa đơn cố định (tối đa 6 dòng: tên, số tiền, ngày đến hạn; thêm/xóa);
  trả sau/trả góp đến hạn trước kỳ lương; mục tiêu tiết kiệm (tên, cần bao nhiêu, đã có, góp mỗi tháng);
  phần "Nâng cao" (thu gọn): đã chi cho sở thích tháng này, hạn mức từng nhóm.
- Ô tiền: chỉ nhận số, hiện kèm dạng `12.000.000đ` khi gõ. Lỗi ghi ngay dưới ô, nút "Lưu" khóa khi còn lỗi.
- Lưu vào `localStorage` (`momo_agent_wallet_v1`), chọn hồ sơ `custom`; thanh bên và modal ví hiện số của ví này.
- Mỗi câu chat với hồ sơ `custom` gửi kèm `wallet`.

**Engine**
- `api.py`: `ChatIn.wallet` (mô hình `WalletIn`, có giới hạn: tiền 0..10 tỉ, ngày 1..31, tên ≤ 40 ký tự, ≤ 6 hóa đơn).
  Sai thì 422, web báo lỗi trong form chứ không vỡ chat.
- `finance.py`: `profile_from_wallet(wallet) -> Profile`: điền phần không nhập (tỉ lệ sở thích 10%, hạn mức nhóm chia theo
  tỉ lệ thu nhập như hồ sơ mẫu gần nhất). `persona == "custom"` mà thiếu `wallet` thì quay về hồ sơ mặc định.
- `POST /api/wallet/preview`: nhận `wallet`, trả "tiền rảnh đến ngày lương" để modal và thanh bên hiển thị, không
  chép lại công thức của finance sang web.
- Không lưu `wallet` vào SQLite hay session; watchlist vẫn theo `user_id` + hồ sơ (`custom`).

**Minh bạch**: ghi rằng số liệu "Ví của tôi" chỉ nằm trên trình duyệt, được gửi theo từng câu hỏi để tính và để
Claude viết lời, server không lưu.

## Kiểm
- Test engine: dựng `Profile` từ `wallet` (đủ, thiếu, sai → 422), kiểm ví dùng đúng số của người dùng, hồ sơ mẫu không đổi.
- `web/e2e/ui_checks.py`: mở modal, bắt đầu từ mẫu, sửa số dư, lưu, tải lại trang vẫn còn, một câu chat dùng số mới.

## Để người làm tự quyết
Bố cục chi tiết của form, cách chia hạn mức nhóm mặc định, chữ hướng dẫn trong từng ô.
