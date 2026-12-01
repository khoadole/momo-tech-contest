# Gộp nhánh huy/bang-chung và chạy trên máy 84

## Tìm trên web bằng Claude (01/12, 16:40): ĐÃ ở `main` (f9b1301), CHƯA chạy trên 3200

- **Đổi từ tự đọc Google sang công cụ tìm web của Claude (Khuy duyệt 01/12).** Tự đọc Google bị chặn ngay lần tìm thật
  đầu tiên từ máy 84 (khoảng 15:34, trang `google.com/sorry`); nhánh `huy/google-search` đã xoá, Chrome Google đã tắt.
- Code: `engine/src/momo_agent/retail/websearch.py`. Một lần gọi API với công cụ `web_search_20250305`,
  `allowed_domains` = các chuỗi bán lẻ đang bật; chỉ dùng URL của kết quả, giá vẫn đọc trên trang bán. Bật bằng
  `ENABLE_WEB_SEARCH=1` trong `engine/.env` (cần key Claude của engine).
- Đo thật trên máy 84 với `claude-haiku-5-5`: khoảng 4 giây và 0,012 USD mỗi câu hỏi (1 lần tìm, 16-21 nghìn token vào).
  Qua engine thử 8201: "oppo reno13 f" ra giá trang FPT Shop 9.990.000đ; "iphone 16e 128gb" và "iphone 12 mini" xem đủ 8
  chuỗi (kể cả ĐMX, TGDĐ) nhưng trang hết hàng hoặc không ghi giá; "tai nghe airpods 4" không đổi. 392 test.
- **Chưa chạy trên 3200 vì thư mục của Khoa đang có người sửa:** từ 15:13 đến 16:40 có 14 file sửa chưa commit và 4
  file mới (có `docs/superpowers/`), và lúc 16:31 engine 8200 và web 3200 được khởi động lại bằng code đang sửa đó (trong
  tmux `momo-engine`, `momo-web`). `git pull` bị từ chối vì đụng `about.py` và `room.py`; không ai stash hay ghi đè.
  Người đang sửa commit xong thì gộp `main` (sẽ phải gộp tay `about.py`, `room.py`), thêm `ENABLE_WEB_SEARCH=1` vào
  `engine/.env`, rồi khởi động lại engine.

## Cập nhật 01/12, 14:40: tìm thêm trên trang các chuỗi bán lẻ cho món ngoài danh sách

- Máy 84, bản 3200/8200 của Khoa chạy `main` 3001d4a: món ngoài 150 món giờ được tìm cả trên trang 6 chuỗi bán lẻ (danh
  sách link lưu sẵn ở `dataset/retail_catalog/`), không chỉ Shopee và Lazada. Chi tiết: `docs/EVIDENCE_GATES.md`, mục
  cuối.
- Chỉ khởi động lại engine 8200 (tmux `momo-engine`); web không đổi nên không build lại. 386 test qua trên máy 84.
- Thử qua 3200 từ laptop: "iphone 12 mini" vẫn "Chưa đủ dữ liệu" nhưng thẻ nêu từng chuỗi (CellphoneS hết hàng,
  MediaMart không còn trang...); "samsung galaxy s24 fe" ra giá trang FPT Shop 12.490.000đ; "tai nghe airpods 4" không đổi;
  e2e desktop và mobile đạt.
- Bản thử 8201 dùng để kiểm trước đã tắt lại.

## Trạng thái (01/12, 13:40): chỉ còn một bản, web 3200 của Khoa

Khuy chốt 01/12: gộp hết vào bản của Khoa và chỉ chạy một bản. Trước đó tài liệu này ghi "không đụng bản 8200 của
Khoa"; quy tắc đó không còn áp dụng.

- **Link dùng và nộp:** `http://100.80.63.84:3200` (máy trong cùng tailnet). Mở lại trang thì nhấn Ctrl+Shift+R.
- **Code:** thư mục của Khoa `/home/cxview/data/khoa.do/randomshit/momo-tech-contest`, fast-forward 79b75ee lên
  `main` 28d0262 (cây làm việc sạch trước khi kéo). 379 test qua trên máy 84.
- **Cấu hình:** thêm 4 dòng vào cuối `engine/.env` của Khoa: `ENABLE_LIVE_PRICES=1`, `PRICE_SERVICE_URL`,
  `PRICE_SERVICE_TOKEN` (service giá mới của Khuy) và `ENABLE_RETAIL_PAGES=1`. Bản `.env` cũ lưu ở
  `engine/.env.bak-2026-12-01` (git bỏ qua).
- **Tiến trình:** engine 8200 ở tmux `momo-engine`, web 3200 ở tmux `momo-web`, cùng lệnh Khoa vẫn dùng:
  `uv run uvicorn momo_agent.api:app --host 127.0.0.1 --port 8200 --env-file .env` và
  `npx next start -H 100.80.63.84 -p 3200` (node v22 của nvm, web đã build lại vì `next.config.ts` đổi).
- **Bản thử 8201/3201 đã tắt** (tmux `huy-engine`, `huy-web`). Các mục bên dưới nhắc 8201/3201 là lịch sử.
- **Đã kiểm qua 3200 từ laptop (13:38-13:40):**
  - "iphone 12 mini" giờ hỏi Shopee và Lazada trực tiếp (64 và 40 tin) thay vì câu cũ "bản thử mới quét 150 món".
    Kết luận vẫn là "Chưa đủ dữ liệu", vì cả 104 tin đều là phụ kiện hoặc máy khác.
  - "tai nghe airpods 4" ra "Mua ngay" ở Hoàng Hà 2.990.000đ, giá đọc trên trang chuỗi bán lẻ.
  - `web/e2e/flow.py`: desktop và mobile đạt.
- **Quay lại bản cũ nếu cần:** `git checkout 79b75ee`, chép `engine/.env.bak-2026-12-01` đè lên `engine/.env`, build
  lại web, rồi khởi động lại hai tmux trên.

## Trạng thái (01/12, chiều): thêm giá trên trang chuỗi bán lẻ, lọc đánh giá, bảo hành

- **Service giá mới của Khuy, `/v1/status` lúc 12:58:** Shopee `ok` (lần đọc gần nhất 12:39), Lazada `ok` (12:45),
  extension đang kết nối, cảnh báo Telegram bật. Trong các lần chạy thật 11:22-12:57, Shopee trả 51-64 tin mỗi câu, và
  trang sản phẩm Shopee có huy hiệu Mall: Apple Flagship Store và SamCenter Official Store được nhận là chính hãng.
  Lỗi crawl Shopee của tối 30/11 không còn trên service này.

- **Đã chạy lại 9 câu thật (11:22, vòng 2, sau c5623e7).** 7 câu ra thẻ đúng luật. Câu S25 Ultra lần đầu ra "Mua
  ngay" nhờ giá Shopee Mall đã xác nhận: SamCenter Official Store 25.290.000đ. Link Lazada đọc được vì Lazada hết tạm
  dừng. Hai câu (WH-1000XM5, máy giặt FV1409S4M1) bị proxy web cắt ở giây 30, vì đọc cả Shopee lẫn Lazada mất hơn 30
  giây. Đã sửa ở bfaaf8f: `proxyTimeout` 120 giây, engine gửi dòng tiến trình 6 giây một lần. Kết quả lưu ở
  `momo-run/test-2026-12-01-r2/` trên máy 84.
- **Lọc đánh giá và bảo hành (7001bc0):**
  - đánh giá quảng cáo không được tính;
  - lời chê hàng giả hoặc bảo hành ở đúng nơi bán được chọn được trích ra;
  - thẻ ghi rõ đánh giá đọc ở đâu;
  - bảo hành chỉ hiển thị, không chặn kết luận (Khuy chốt).
- **Giá trên trang chuỗi bán lẻ** (`ENABLE_RETAIL_PAGES=1`, gói `engine/src/momo_agent/retail/`, bản đồ
  `dataset/retail_pages.jsonl`): chi tiết ở `docs/EVIDENCE_GATES.md`, mục "Retailer pages".
  - **Bản đồ:** 110 giá đã xác nhận trên trang cho 37 trên 150 món, ở 7 site.
  - **Máy 84** đang chạy `main` 243a820 với `ENABLE_RETAIL_PAGES=1` trong `momo-run/live.env`; 379 test qua. Bản này
    có các luật Khuy chốt chiều 01/12, xem `docs/EVIDENCE_GATES.md` mục cuối. Từ 1075932: lời @taichinh do Claude viết cũng qua bộ kiểm của code (số tiền phải có trong dữ kiện, không hứa "không ảnh
    hưởng" khi có phép kiểm ví trượt). Thử thật 3 câu với Claude Haiku: 9 lần gọi, 1 lời bị chặn và thay bằng câu
    viết theo luật. Shop từng rao một món rẻ bất thường được nhớ 24 giờ cho món đó.
    - `web/e2e/flow.py` qua đường hầm tới cổng 3201: desktop và mobile đạt, 0 lỗi JavaScript.
    - Câu ví dụ đầu "tai nghe airpods 4" ra "Mua ngay" (7/7 bước) ở Hoàng Hà 2.990.000đ, giá đọc trên trang.
    - Câu 4, 5, 7, 8 của bộ 9 câu chạy lại lúc 12:35, đều dưới 13 giây. Lượt dài hơn 30 giây chưa xảy ra lại trên
      đường thật; bản sửa proxy mới được kiểm bằng test.
  - **Giới hạn đã biết:**
    - Luật cùng shop nhớ shop bị đánh dấu trong bộ nhớ của engine (24 giờ, mất khi khởi động lại). Trước 1075932 nó
      chỉ nhìn trong một câu trả lời: lúc 12:35 service không trả tin 4.980.000đ nữa, nên thẻ máy giặt FV1409S4M1
      lại chọn tin 6.497.857đ của chính shop đó.
    - Món không ghi cấu hình mà các tin bán ghi nhiều cấu hình khác nhau (13 trên 150 món, như Galaxy A17) thì thẻ
      nói rõ là đang lẫn cấu hình và ra "Cần kiểm thêm".
  - **Thử thật 7 câu qua cổng 3201 (12:05 và 12:22):** 9,7-23 giây mỗi câu. Kết quả:
    - WH-1000XM5: "Mua ngay" ở MediaMart 6.480.000đ, có dòng "Bảo hành: 12 Tháng (trang MediaMart ghi)";
    - S25 Ultra: "Mua ngay" ở MediaMart 23.990.000đ;
    - iPhone 16: "Mua ngay" ở Apple Flagship Store trên Shopee 21.990.000đ;
    - nồi chiên HD9252: "Mua ngay" ở FPT Shop 1.990.000đ;
    - iPhone 15: "Cần kiểm thêm", vì giá rẻ nhất chỉ thấy qua websosanh.
  - **Dựng lại bản đồ** (khoảng 16 phút, các site chạy song song): `cd engine && ENABLE_RETAIL_PAGES=1 uv run python
    ../dataset/build_retail_map.py`. Chạy tiếp được, vì script bỏ qua những cặp món và site đã ghi. Sau khi đổi luật
    khớp, chạy `... build_retail_map.py recheck` (không gửi request) để áp luật mới lên các dòng đã có.
  - **Tắt tính năng:** xoá dòng `ENABLE_RETAIL_PAGES=1` trong `live.env`, rồi khởi động lại tmux `huy-engine`.

## Trạng thái (01/12, ~10:30): giá trực tiếp BẬT, dùng service mới của Khuy

- Khuy dựng service cào Shopee + Lazada mới, gọi qua Tailscale `http://100.77.135.71:8300` (`192.168.1.29:8300` chỉ
  trong Wi-Fi của máy đó). Engine thử 8201 trên máy 84 trỏ sang service này, `ENABLE_LIVE_PRICES=1`, token riêng của
  service mới nằm trong `~/Documents/huy.khanh/momo-run/live.env` (quyền 600). Cấu hình cũ (service máy 84) lưu ở
  `live.env.84-service`.
- Code chạy: `main` 997c0f0 (gồm commit 79b75ee của GadGadGad). 306 test trên máy 84; web build lại.
- Thử thật qua cổng 3201: "iphone 16 128gb" (Shopee 63 tin trong 10,5 giây), "máy giặt lg 9kg" (bot hỏi lại mẫu nào vì
  không có số model), "máy giặt lg fv1409s4w" (chỉ thấy gioăng và van linh kiện: "Chưa đủ dữ liệu"), e2e desktop và
  mobile đạt với Claude Haiku.
- Service mới: Lazada bị captcha ngay lần đầu rồi tạm dừng; cảnh báo Telegram đang tắt nên không ai được báo khi bị chặn.
- Quay về service máy 84: `cp ~/Documents/huy.khanh/momo-run/live.env.84-service ~/Documents/huy.khanh/momo-run/live.env`
  rồi khởi động lại tmux `huy-engine` như lệnh bên dưới.

## Trạng thái (01/12, 08:10, Khuy cho phép gộp, đẩy và chạy)

- `main` trên GitHub: e589df6 lên edf67ed (fast-forward), nhánh `huy/bang-chung` cũng đã đẩy.
- Máy 84, bản thử của Khuy `~/Documents/huy.khanh/momo-tech-contest` ở edf67ed: engine cổng 8201 (tmux `huy-engine`),
  web cổng 3201 (tmux `huy-web`). Script chạy ở `~/Documents/huy.khanh/momo-run/`. Engine đọc key Anthropic thẳng từ
  `engine/.env` của Khoa (không chép); cấu hình giá trực tiếp ở `momo-run/live.env` (quyền 600).
- Đã kiểm: 300 test trên máy 84; 4 câu ví dụ qua cổng 3201 với Claude Haiku thật (12 lần gọi, 0 câu mẫu, 0 lời bị
  chặn); `web/e2e/flow.py` từ laptop qua đường hầm SSH: desktop và mobile đạt.
- Bản 8200 của Khoa không đụng. Khoa vẫn còn sửa chưa commit ở 6 file, trong đó `room.py` và `shop.py`: Khoa tự gộp.
- **Giá trực tiếp đang tắt.** Điều kiện Khuy đặt (lô cào đã dừng, Shopee đã qua captcha) chưa đạt lúc 08:03: tmux
  `huy-batch-shopee` và `huy-batch-lazada` còn chạy, Lazada báo captcha từ 02:02. Khi đủ điều kiện, bật bằng:

```bash
sed -i 's/^ENABLE_LIVE_PRICES=0/ENABLE_LIVE_PRICES=1/' ~/Documents/huy.khanh/momo-run/live.env
tmux kill-session -t huy-engine; tmux new -d -s huy-engine ~/Documents/huy.khanh/momo-run/engine-8201.sh
curl -s http://127.0.0.1:8201/api/about | grep -o "hỏi trực tiếp"   # in ra một dòng là đã bật
```

Các mục dưới là các bước đã chuẩn bị trước đó, giữ lại để chạy lại khi cần.

## Chuẩn bị (01/12)

Nhánh `huy/bang-chung` đi từ `main` e589df6 và `main` trên GitHub chưa đổi từ đó, nên gộp được kiểu fast-forward.

## 1. Gộp trên laptop

```bash
cd momo-tech-contest-soi-link
git fetch origin && git log --oneline origin/main -1     # còn là e589df6 thì fast-forward được
git checkout main && git merge --ff-only huy/bang-chung
cd engine && env -u ANTHROPIC_API_KEY uv run pytest -q  # 316 test (01/12)
git push origin main huy/bang-chung
```

Nhánh dữ liệu Shopee/Lazada (`huy/du-lieu-shopee-lazada-2026-12-01` trong clone `momo-tech-contest`, chưa commit) sửa
`shop.crawl()`; bản vá đó ghép sạch lên nhánh này (đã thử `git apply --3way --check` ngày 01/12). Commit nhánh dữ liệu
trước, rồi rebase hoặc merge lên `main` mới.

## 2. Máy 84

- Bản của Khoa ở `/home/cxview/data/khoa.do/randomshit/momo-tech-contest` (cổng 8200) có sửa chưa commit ở 6 file, trong đó
  `room.py` (`select_handler`, dòng import) và `shop.py`. Không pull, stash hay restart bản đó; báo Khoa để Khoa tự gộp.
- Bản thử của Khuy ở `~/Documents/huy.khanh/momo-tech-contest` (clone từ bundle, HEAD e589df6). Đưa code mới lên bằng
  `git bundle` hoặc pull từ GitHub sau bước 1, rồi:

```bash
cd ~/Documents/huy.khanh/momo-tech-contest/engine
uv run pytest -q
# .env: ANTHROPIC_API_KEY, CLAUDE_MODEL; muốn giá trực tiếp thì thêm ENABLE_LIVE_PRICES=1,
# PRICE_SERVICE_URL=http://127.0.0.1:8300 và PRICE_SERVICE_TOKEN lấy từ ~/.momo-price-service/service.env
tmux new -d -s huy-engine 'uv run uvicorn momo_agent.api:app --host 127.0.0.1 --port 8201 --env-file .env'
cd ../web && npm ci && npm run build && ENGINE_URL=http://127.0.0.1:8201 npm run start -- -p 3201
```

Không bật giá trực tiếp khi lô cào `batch_crawl.py` đang chạy: hai bên dùng chung giới hạn 20 lần tải trang Shopee mỗi giờ.

## 3. Kiểm sau khi chạy

1. `curl -s http://127.0.0.1:8201/api/health`: `llm.enabled` phải là `true` khi có key.
2. `curl -s http://127.0.0.1:8201/api/about`: phần `data.notes` nói đúng giá trực tiếp đang bật hay tắt.
3. Trên web, bấm lần lượt 6 câu ví dụ:
   - "tai nghe xiaomi redmi buds 6" phải ra "Mua ngay";
   - link Tiki Sony WF-1000XM5 phải chạy đủ 4 lượt (kết luận, ví, mẫu thay thế, kiểm mẫu thay thế);
   - "iphone 15 128gb" phải ra "Cần kiểm thêm" kèm điều còn thiếu.
4. Khi bật giá trực tiếp: hỏi "máy giặt lg 9kg" (món ngoài 150 món). Dòng "Đang đọc giá Shopee, Lazada..." phải hiện, sau
   đó có thẻ với nguồn Shopee/Lazada, hoặc câu "đã hỏi thêm Shopee và Lazada" nếu sàn chặn. Xem `sources` trong bước
   "Thu thập tin bán" để biết trạng thái từng sàn.
5. `web/e2e/flow.py` (cần Playwright và Chrome/Edge): in `desktop ok` và `mobile ok`.
