# seller_review: danh sách nhà bán tin cậy theo nhóm hàng

**Trạng thái:** Claude đề xuất, chưa duyệt (đọc trang ngày 01/12/2026). Mọi tiêu chí, bậc và verdict trong thư mục này là đề xuất của Claude subagent; Khuy chưa duyệt.

**Dùng để làm gì:** engine chạy một lượt tìm web mở cho sản phẩm người dùng hỏi, lấy top-k URL, rồi chỉ giữ URL có tên miền nằm trong danh sách nhà bán tin cậy của nhóm hàng đó, sau đó mới mở trang đọc giá, bảo hành, đánh giá. Mỗi file `<category>.json` là danh sách đó cho một nhóm trong `dataset/products.txt`.

**Đề xuất cách lọc (Claude, chưa duyệt):** giữ một URL khi tên miền khớp chính xác `domains` của một site có `tier` là A hoặc B **và** `verdict` là `use_for_price` **và** không có `needs_owner_read: true`. Site có `needs_owner_read` (Hasaki, Medicare, Con Cưng) chỉ bật sau khi Khuy đọc câu điều khoản. Site `chưa xếp` hoặc verdict khác thì không mở trang.

## Kết quả theo nhóm

| Nhóm | Dùng được (A/B và use_for_price) | Dùng được, chờ Khuy đọc câu điều khoản | Còn chờ hoặc thiếu dữ liệu | Ghi chú |
| --- | --- | --- | --- | --- |
| beauty | nhathuoclongchau, cocolux, lamthaocosmetics, lido (B) | hasaki, medicare (B) | cocoon (A, chờ tín hiệu AI), pharmacity (chờ tín hiệu AI), thegioiskinfood, guardian, watsons, skin1004vietnam (thiếu dữ liệu) | myphamthuanchay, jaaushop, depxinh là hộ kinh doanh: điều khoản không chặn nhưng `chưa xếp` |
| health | nhathuoclongchau (B) | medicare (B) | pharmacity, trungsoncare (chờ tín hiệu AI), nhathuocankhang, guardian, watsons (thiếu dữ liệu) | Thiết bị y tế ở chuỗi điện máy: xem `retailers_json_refs` |
| grocery | avakids, emartmall (B) | concung (B) | thegioisua, 3sach, bibomart, horeco (thiếu dữ liệu) | cooponline `chưa xếp` vì tự mô tả là sàn nhiều người bán. moby `do_not_use` vì robots cấm mọi bot ngoài Google |
| fashion | bitis (A, cửa hàng của hãng) | | themix, footgearh, giaynhatchinhhang, vuahanghieu, adidas_vn (thiếu dữ liệu) | Ba nhà bán giày từ tìm kiếm thật đều là hộ kinh doanh |
| phone | viettablet, tymo (B), cộng các chuỗi trong retailers.json | | xtmobile, dienthoaigiakho (thiếu dữ liệu) | didongmoi `chưa xếp`. didongviet có trong tìm kiếm thật nhưng retailers.json ghi `do_not_use` |
| computer, audio, accessory, gaming, home | chỉ tham chiếu retailers.json | | | Không mở trang mới; xem `retailers_json_refs` và `not_reviewed`. Nhóm home chưa xong |

## Việc Khuy cần quyết

1. **Tín hiệu AI trong robots.txt** (giống GearVN trong retailers.json): Cocoon (hãng của sản phẩm người dùng thật đã hỏi), Pharmacity và Trung Sơn chặn ClaudeBot bằng tên nhưng không nhắc Claude-User. Cocoon và Pharmacity còn có dòng `Content-Signal: search=yes,ai-train=no,use=reference` (mẫu của Cloudflare). Claude không mở thêm trang của ba site này.
2. **Hộ kinh doanh:** Claude xếp `chưa xếp` (không vào danh sách tin cậy) cho site chỉ là hộ kinh doanh và chưa thấy quy mô. Khuy có muốn nới không.
3. **Câu điều khoản chặt nhưng không nói về bot:** Medicare ("khai thác dưới bất kỳ hình thức nào bất kỳ Nội Dung nào"), Con Cưng ("Nghiêm cấm sao chép, sử dụng khi chưa có sự đồng ý"), Hasaki (cấm "chương trình hay công cụ" khai thác dữ liệu "bất hợp pháp"). Claude để `use_for_price` theo cách đã làm với MediaMart và CellphoneS; Khuy nên đọc câu gốc trong file.
4. **Câu mẫu "can thiệp hệ thống":** 8 site (lido, myphamthuanchay, jaaushop, depxinh, concung, didongmoi, emartmall, cooponline) có câu "không được sử dụng bất kỳ chương trình, công cụ hay hình thức nào khác để can thiệp vào hệ thống hay làm thay đổi cấu trúc dữ liệu". CellphoneS trong retailers.json có đúng câu này và không bị xếp `do_not_use`. Claude đọc câu này là cấm phá hệ thống, không cấm đọc trang, nên giữ `use_for_price`; Khuy xác nhận một lần cho cả nhóm.
5. **Co.op Online là sàn:** quy chế ghi "kết nối giữa các Người bán và Người mua". Claude để `chưa xếp`; Khuy chọn tin ở bậc B hay xử lý như sàn.

## Tiêu chí (Claude đề xuất, mở rộng từ note 29/11 mục 2.1)

- **A:** cửa hàng chính thức của hãng; hoặc nhà bán mà trang của chính hãng liệt kê là nơi mua; hoặc chuỗi toàn quốc có quy mô đã kiểm toán. Trong file, `tier` là bậc mặc định của nhà bán, còn `tier_labels` ghi hãng nào liệt kê nhà bán đó (A theo hãng đó), giống cách làm của retailers.json.
- **B:** chuỗi hoặc cửa hàng chuyên ngành có pháp nhân kiểm được (tên công ty, MST) và có quy mô. Nhiều site ghi "B yếu" vì chưa đọc được số cửa hàng hoặc MST; lý do nằm ở `tier_reasons`.
- **chưa xếp (mới, Claude thêm):** chưa đủ để B nhưng cũng không có bằng chứng ngược để Loại: hộ kinh doanh chưa thấy quy mô, hoặc không đọc được pháp nhân (trang 403, trang chỉ có khung JS), hoặc không mở vì chờ quyết định.
- **C:** gian chính hãng trên sàn. Không xét ở đây; shopee.vn, lazada.vn, tiki.vn, sendo.vn chỉ nằm trong `excluded`.
- **Loại:** chưa dùng cho site nào trong lượt này.

**Nguồn "hãng liệt kê" đã đọc được:** trang nơi mua của Cetaphil (ghi Hasaki ở mục cửa hàng trực tuyến), bài viết của Cetaphil liệt kê "Địa chỉ mua sản phẩm Cetaphil chính hãng" (Long Châu, Pharmacity, An Khang, Trung Sơn, Guardian, Watsons, Hasaki và các chuỗi khác; bài ghi tên chuỗi, không ghi tên miền, Claude tự khớp tên miền), trang điểm bán của Bioderma (Pharmacity). Chưa kiểm La Roche-Posay, CeraVe, Senka, Vinamilk, TH, Abbott, Bobby, Huggies, Omron, Philips và các hãng thời trang. Giữ nguyên chữ của hãng: "địa chỉ mua", "điểm bán" không phải "ủy quyền".

## Giá trị verdict

Lấy từ `verdict_values` của retailers.json, cộng một cách dùng mới:
- `use_for_price`: điều khoản không có câu cấm công cụ tự động, bot, cào dữ liệu hay tải về; câu "mục đích thương mại" không chặn vì Khuy đã coi app là phi thương mại. Đây là cách đọc của Claude, không có nghĩa web đã cho phép.
- `do_not_use`: điều khoản cấm công cụ tự động hoặc cấm tải về. **Thêm:** robots.txt cấm trang sản phẩm với mọi bot (trường hợp moby.com.vn).
- `pending_ai_signal`: robots chặn ClaudeBot hoặc có Content-Signal, chờ Khuy như GearVN.
- `insufficient_data`: chưa đọc được điều khoản, pháp nhân, hoặc trang bị chặn (403, khung JS). Site không có trang điều khoản nào cũng để ở đây, vì chưa chứng minh được là không có câu cấm.

## Ý nghĩa các trường

Theo mẫu trong yêu cầu, thêm vài trường (đánh dấu *):
- `domains`, `hosts`: tên miền để so khớp, và host đã thấy thật khi tải trang (có ghi chuyển hướng trong `robots.summary`).
- `retailers_json_id`: id trong `engine/src/momo_agent/retail/retailers.json` nếu có.
- `priority_source`*: site có trong danh sách host xuất hiện trong lượt tìm web thật của engine ngày 01/12 (điều phối viên gửi).
- `legal_entity`: tên, `tax_id` (MST, hoặc số đăng ký hộ kinh doanh, hợp tác xã; loại số ghi ở `tax_id_note`*), URL trang đọc được, câu trích nguyên văn, ngày đọc. `quote_2`* là câu trích thứ hai; `quote_source`*/`tax_id_source`* ghi khi câu lấy từ JSON-LD.
- `tier`, `tier_labels`*, `tier_reasons`: xem phần tiêu chí.
- `brand_listings`: trang của hãng có tên nhà bán, kèm câu trích.
- `registration.bct`: link huy hiệu online.gov.vn tự gắn ở footer. Không mở online.gov.vn vì note 29/11 đã thấy trang đó cần JS và chữ ký truy cập. `tinnhiemmang`: link nếu thấy, chưa mở.
- `scale.stores`: số cửa hàng site tự công bố, kèm câu trích; chưa đối chiếu báo cáo kiểm toán.
- `robots`: tóm tắt, `product_pages_allowed` (đã thử bằng bộ đọc robots theo RFC 9309 với URL sản phẩm mẫu cho '*', ClaudeBot, Claude-User và token của engine `hoicannhac-price-agent`), `ai_bots_named`. `product_pages_allowed_note`* khi kết quả khác nhau theo bot.
- `terms`: câu trích điều khoản kèm URL, ngày đọc. `quote: null` kèm `note` khi đã tìm theo từ khóa mà không thấy câu nào. `terms_missing_reason`* khi không tìm thấy hoặc không đọc được trang điều khoản.
- `verdict`, `verdict_vi`*: xem phần verdict. `needs_owner_read`*: `true` khi Claude để `use_for_price` nhưng câu điều khoản đủ chặt để Khuy nên đọc trước khi bật.
- `price_machine_readable`: một trang sản phẩm mẫu, có JSON-LD Offer bằng VND không, giá thấy được, ghi chú (microdata, lệch giá, biến thể).
- `warranty_policy`: URL chính sách đổi trả hoặc bảo hành và câu chính.
- `reviews_on_page`: `yes` (đánh giá có trong HTML), `no` (trang ghi 0 đánh giá hoặc không có), `script` (tải bằng JS), `unknown` (số đánh giá lệch nhau hoặc chưa rõ).
- `retailers_json_refs`*, `see_also`*: ở các file nhóm công nghệ (và health), tham chiếu site đã có trong retailers.json, kèm bằng chứng có bán nhóm đó (số offer trong `dataset/offers.jsonl`, nguồn websosanh crawl 29/11, dạng "tổng/khớp truy vấn") và nhãn hãng liên quan. Bậc và verdict của các site này xem ở retailers.json, không chép lại.
- `excluded`, `not_reviewed`: site loại kèm lý do; site chưa xét kèm lý do.

## Cách làm và giới hạn

- **Đọc robots.txt trước** mỗi host, rồi mới mở trang khác. Không mở site có robots 403 (Watsons, adidas.com.vn) hoặc robots cấm (moby). Riêng trang chủ cocoonvietnam.com đã được tải một lần trước khi Claude đọc kỹ nhóm ClaudeBot trong robots; sau đó không mở thêm trang nào của Cocoon, Pharmacity, Trung Sơn.
- **Khoảng 5 lần tải mỗi site.** URL sản phẩm lấy từ công cụ tìm web (chỉ dùng URL, không dùng đoạn tóm tắt làm dữ kiện).
- **User-Agent:** Claude tải bằng User-Agent của trình duyệt Chrome. Engine dùng User-Agent thật của mình (`HoiCanNhac-price-agent/0.1`), nên trang Claude đọc được chưa chắc engine đọc được; Guardian, vuahanghieu, An Khang, Bibo Mart cho thấy trang có thể trả 403 hoặc chỉ có khung JS.
- **Tìm câu cấm bot trong điều khoản:** quét toàn bộ trang điều khoản đã tải theo từ khóa (tự động, robot, bot, thu thập, cào, crawl, scrap, trích xuất, tải về, tải xuống, công cụ, phần mềm, thiết bị, lưu trữ, sao chép, khai thác) rồi đọc từng kết quả. Trang điều khoản dựng bằng JS thì ghi là không đọc được.
- **Kiểm câu trích:** một script so các trường `legal_entity.quote`, `quote_2`, `terms[].quote`, `brand_listings[].quote`, `warranty_policy.quote`, `scale.quote` (99 câu) với bản HTML lưu tạm của trang ở đúng URL ghi kèm (bỏ thẻ HTML, gộp khoảng trắng, chuẩn hóa Unicode NFC); kiểm mọi `tax_id` và `price_seen` có trong trang đã lưu của site đó; kiểm chữ trong nháy đơn ở `notes`, `tier_reasons` và ghi chú giá (các chỗ còn lại không khớp là nhãn của Claude như 'chưa xếp' hoặc chữ trong robots). Lần chạy cuối: 0 lỗi. Trường `robots.summary` là tóm tắt, không phải câu trích. Bản HTML thô không lưu vào repo.
- **Không làm:** không mở online.gov.vn, tinnhiemmang.vn; không tìm báo cáo lừa đảo cho từng site (`scam_reports` để trống nghĩa là chưa tìm, không phải là sạch).

## Còn lại

- Nhóm home, computer, audio, accessory, gaming chưa có site mới; nên xét tiếp: dienmaycholon.com, hc.com.vn (home); store.sony.com.vn, bachtungps.com.vn, nshop.com.vn (gaming, audio); shopdunk.com và các chuỗi có nhãn Apple AU trong note 29/11 (phone).
- Trang nơi bán của hãng cho grocery (Vinamilk, TH, Abbott, Bobby, Huggies), health (Omron, Philips, Oral-B) và thời trang (Nike, Converse, Vans, Crocs, Charles & Keith): chưa kiểm, nên chưa có nhà bán A theo hãng ở các nhóm này.
- Số cửa hàng và MST còn thiếu ở Hasaki, Con Cưng, AVAKids, Medicare.
- Trang điều khoản chưa tìm thấy ở Thế Giới Skinfood, Thế Giới Sữa, 3Sach, Horeco, The Mix, FootGear H, XTmobile.
