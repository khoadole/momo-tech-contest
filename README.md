# Veribuy (MVP)

Veribuy = Verify + Buy: kiểm trước, mua sau.

Chat nhóm với **2 trợ lý** trước khi xuống tiền: **@muasam** tìm giá, lọc review nhiều nguồn, chọn nơi đáng tin và gợi ý mẫu thay thế khi vượt ngân sách; **@taichinh** kiểm món đó có hợp với ví *của bạn* lúc này không (khung riêng *"chỉ mình bạn thấy"*). Challenge: https://techday.momo.vn/topic.html

**Minh bạch từng bước (từ 01/12):** mỗi câu trả lời của @muasam kèm chuỗi bằng chứng 8 bước (hiểu món, soi link, thu thập tin bán, lọc đúng sản phẩm, so giá, độ tin nơi bán, đọc đánh giá, kết luận). Mỗi bước ghi đạt hay chưa, bằng chứng (nguồn, link, giờ đọc) và luật đã áp. "Mua ngay" chỉ khi mọi bước có bằng chứng; thiếu bước nào thì bot nói "Cần kiểm thêm", nêu rõ thiếu gì và người dùng tự kiểm được gì. Nút "Minh bạch" (`GET /api/about`) công khai luật, ngưỡng, nguồn dữ liệu, giới hạn và dữ liệu người dùng đi đâu.

## Chạy
```bash
# engine (Python 3.12, uv) — http://127.0.0.1:8200
cd engine && uv run uvicorn momo_agent.api:app --host 127.0.0.1 --port 8200 --env-file .env

# web (Next.js 16, Node ≥ 20.9) — http://localhost:3200
export PATH="$HOME/.local/share/fnm/aliases/default/bin:$PATH"
cd web && npm run build && npm run start -- -p 3200

# kiểm thử
cd engine && env -u ANTHROPIC_API_KEY uv run pytest -q   # 394 test (01/12): luật + cổng bằng chứng + chiến thuật + luồng chat + soi link + Minh bạch + giá trực tiếp + nhãn web/engine khớp nhau (không cần key)
cd engine && uv run python -m momo_agent.eval -v         # chấm luật trên tập nhãn
uv run --no-project --with playwright==1.65.2 python web/e2e/flow.py <out_dir>   # e2e trình duyệt, cần web + engine đang chạy
uv run --no-project --with playwright==1.65.2 python web/e2e/ui_checks.py <out_dir>   # modal, watchlist theo trình duyệt, dòng stream lỗi (cách chạy engine không key ở đầu file)
```
Claude: đặt `ANTHROPIC_API_KEY` trong `engine/.env` (mặc định `claude-opus-5-5`, đổi bằng `CLAUDE_MODEL`, vd `claude-haiku-5-5` rẻ hơn ~40×).
Không có key → câu trả lời viết theo mẫu, mọi quyết định vẫn chạy như cũ.
Giá Shopee/Lazada trực tiếp (tắt mặc định): đặt `ENABLE_LIVE_PRICES=1`, `PRICE_SERVICE_URL`, `PRICE_SERVICE_TOKEN` trong `engine/.env` (xem `.env.example` và `engine/src/momo_agent/live.py`). Khi bật, mỗi câu hỏi về một món gọi momo-price-service một lần (10-20 giây, giao diện hiện dòng "Đang đọc giá Shopee, Lazada..."), món ngoài 150 món cũng tra được; service lỗi hay bị chặn thì thẻ ghi rõ sàn nào thiếu, lượt chat không vỡ. Đã chạy với service thật ngày 01/12 (máy 84).
Giá trên trang các chuỗi bán lẻ (tắt mặc định): `ENABLE_RETAIL_PAGES=1`. Với món trong `dataset/`, bot mở lại trang sản phẩm đã tìm sẵn trong `dataset/retail_pages.jsonl` (CellphoneS, FPT Shop, Điện Máy Xanh, Viettel Store, Hoàng Hà, Phong Vũ, MediaMart; Khuy chọn 01/12) để đọc giá, còn hàng, bảo hành; chỉ nhận giá đúng biến thể, có hiện trên trang và còn hàng. Mọi request qua `engine/src/momo_agent/retail/fetch.py` (đọc robots.txt trước, cách nhau ≥ 2 giây mỗi site, dừng khi bị chặn). Dựng lại bản đồ: `cd engine && ENABLE_RETAIL_PAGES=1 uv run python ../dataset/build_retail_map.py`.
Tìm trang nơi bán bằng search của Claude (tắt mặc định): `ENABLE_WEB_SEARCH=1`. Phần tìm chạy bằng model riêng `WEB_SEARCH_MODEL`, để trống là `claude-haiku-5-5`, không bao giờ dùng `CLAUDE_MODEL` của phần chat (Khuy 01/12). Claude chỉ trả link; giá luôn do code đọc trên trang. Mỗi lần tìm và đọc trang đều lưu vào SQLite `RETAIL_DB_PATH` (mặc định `~/.momo-engine/retail.db`): câu đã tìm thì lấy lại từ đó, không tìm lại; trang đã đọc dùng lại trong 6 giờ (Khuy 01/12). Xem hàng đợi site lạ: `sqlite3 ~/.momo-engine/retail.db "select * from seller_candidates order by seen desc"`.
Soi link chạy offline. `ENABLE_LIVE_REPUTATION=1` bật thêm tra tuổi tên miền (RDAP) cho link lạ, `GOOGLE_SAFE_BROWSING_KEY` bật tra Google Safe Browsing; cả hai mặc định tắt và gửi tên miền hoặc cả link ra ngoài (chi tiết ở `engine/src/momo_agent/linkcheck/reputation.py`).

## Kiến trúc: Code quyết định, LLM hiểu & viết lời
| Bước | File | Ai làm |
|---|---|---|
| Hiểu câu chat (sản phẩm, @mention, trả sau/trả góp) | `engine/src/momo_agent/llm.py` | Claude (JSON schema), có luật dự phòng |
| Soi link lừa đảo trong tin nhắn (tên miền nhái, ký tự trông giống, IP, "@" trước tên miền, link rút gọn, http). Chỉ đọc chữ của link, không mở link. Đỏ: chỉ cảnh báo, dừng lượt đó; vàng: cảnh báo rồi chạy tiếp | `engine/src/momo_agent/linkcheck/`, gọi ở `room.select_handler` | luật |
| Dữ liệu sản phẩm: lấy offer, review và `category` | `shop.crawl`, `live.py`, `retail/pages.py` | đọc `dataset/` (~150 mẫu crawl ngày 29/11); khi bật `ENABLE_LIVE_PRICES`, Shopee/Lazada lấy trực tiếp qua momo-price-service; khi bật `ENABLE_RETAIL_PAGES`, giá trên trang các chuỗi bán lẻ thay giá websosanh của cùng nơi bán |
| Khớp đúng sản phẩm/biến thể, độ tin người bán (kèm căn cứ), giá bất thường | `shop.match`, `seller_trust`, `trust_reasons` | luật |
| Lọc review (ít thông tin / khả nghi → giảm trọng số); chỉ tính review của tin bán khớp đúng sản phẩm | `shop.review_label`, `shop.recommend` | luật |
| Phán quyết theo cổng bằng chứng: Mua ngay / Mua chỗ khác / Cần kiểm thêm / Không nên mua / Chưa đủ dữ liệu; bước nào trượt thì các bước sau không chạy | `shop.recommend` | luật |
| Chuỗi bằng chứng từng bước (trạng thái, bằng chứng có nguồn/link/giờ đọc, luật áp dụng), điều còn thiếu, việc người dùng tự kiểm được | `engine/src/momo_agent/evidence.py`, `card.steps` / `missing` / `next_checks` | luật |
| Gợi ý mẫu thay thế cùng danh mục trong khoảng `0.5×..1× max_budget` | `shop.find_alternatives` | luật |
| Kiểm tra ví: thanh khoản `safe_to_spend` + phí Ví Trả Sau (`bnpl_cost`) + 3 quy tắc ví (`80_20`, `50_30_20`, `envelopes`) + miễn trừ thiết yếu + chờ nguội & giờ công + món ngoài tầm (để dành quá 12 tháng thì khuyên mẫu rẻ hơn, không hẹn ngày lương) | `engine/src/momo_agent/finance.py` | luật |
| Điều phối tuần tự (tính `max_budget` → tìm `alternatives` → gộp phán quyết) & gọi 2 LLM song song | `engine/src/momo_agent/room.py` (HTTP + session: `api.py`) | luật + thread pool |
| Viết tin nhắn cho `@muasam` và `@taichinh` | `llm.say` | Claude, chỉ từ dữ liệu có cấu trúc; chưa đủ review thì Claude không nhận điểm hay trích dẫn review |
| Kiểm lời của Claude cho `@muasam`: không nói mạnh hơn kết luận, không khen chất lượng khi chưa đủ review, không "đảm bảo chính hãng", số tiền phải có trong dữ kiện; sai thì dùng câu mẫu | `room._advisor_text_ok` | luật |
| Phần Minh bạch: vì sao nên dùng, nguồn dữ liệu, luật kèm ngưỡng và người đặt, giới hạn, dữ liệu người dùng đi đâu | `engine/src/momo_agent/about.py` (`GET /api/about`) | tính từ code đang chạy |
| Giao diện chat nhóm (`@mention`), rail trái cài đặt quy tắc ví thu gọn, thẻ quyết định + chuỗi bằng chứng + gợi ý thay thế, khung tài chính riêng, nút Minh bạch | `web/src/app/page.tsx` | — |

## Số đo & Chi phí
Số đo luật trên tập nhãn (`dataset/labeling`, 5 LLM gán + đa số): khớp sản phẩm **83,2%** (137 cặp, 3 ca nhận nhầm là cùng sản phẩm), phân loại review **86,0%** (150 review; 85,3% trước khi sửa lỗi khớp giữa từ ngày 01/12). Lưu ý khi trích:
- Luật được chỉnh trên chính tập này → số trên tập dev, chưa phải tập kín.
- Tập cặp so *tin bán với tin bán*; lúc chạy thật là *câu hỏi với tin bán* (chưa đo riêng). Tin rác còn lọt qua khớp sẽ bị lọc thêm bằng giá (< 0,5× trung vị, hoặc < 0,7× với nơi bán không chính hãng).
- Quét 150 sản phẩm (01/12, sau khi thêm cổng bằng chứng): Mua ngay 27, Cần kiểm thêm 120, Chưa đủ dữ liệu 3, Không nên mua 0. Trước 01/12 là 146 "Mua ngay" và 1 "Không nên mua" vì "Mua ngay" là nhánh còn lại của luật, và review của 63/150 sản phẩm lẫn review của tin phụ kiện, khác biến thể. Lý do "Cần kiểm thêm" chủ yếu: giá rẻ nhất ở nơi chính hãng chỉ thấy qua websosanh (74 sản phẩm), chưa đủ 3 đánh giá có nội dung của đúng tin bán, và mẫu đánh giá bot đọc lệch xa điểm chung của sàn. Hai món từng ra "Không nên mua" (ấm Sunhouse, sữa TH) có lời chê chủ yếu về giao hàng, đổi trả của Tiki, và mẫu đánh giá lệch điểm chung của sàn (ấm: 3,8★ thô trên 80 đánh giá bot đọc so với 4,7★ trên 3.650 đánh giá), nên giờ là "Cần kiểm thêm".
- Phân loại review sau khi sửa lỗi khớp giữa từ ("hong" từng khớp trong "không"): 85,3% lên 86,0% (tập dev).
- Các ngưỡng và luật Claude đề xuất, Khuy duyệt ngày 01/12: 4,0★ cho "Mua ngay"; mẫu đánh giá lệch từ 0,5★ so với điểm chung của sàn (đếm trên ít nhất 3 lần số đánh giá) thì không kết luận chất lượng; giá đã xác nhận được ưu tiên khi đắt hơn tối đa 3%; luật độ tin cậy; "Mua ở chỗ khác" cần nơi bán đáng tin có giá đã xác nhận. Danh sách đầy đủ ở `GET /api/about` và `docs/EVIDENCE_GATES.md`.
- Bộ chấm chat (`python -m momo_agent.eval chat`, 102 câu, 01/12): 0,804 không có key (chỉ luật; trước 01/12 là 0,794); 0,961 với `claude-haiku-5-5`.

Chi phí Claude đo thật 29/11: ~2.000 token vào + ~800 token ra mỗi lượt chat (~5–7 giây).
`claude-opus-5-5` ≈ $0,025/lượt (~800 lượt với $20); `claude-haiku-5-5` ≈ $0,0006/lượt.
Đo lại 01/12 với `claude-haiku-5-5`, 6 lượt: 13 lần gọi, 0 lần phải dùng câu mẫu, mỗi lượt 2,3–5,3 giây. Câu đầu tiên chỉ nêu một món đã có dữ liệu thì bỏ qua lần gọi Claude để hiểu câu (luật đã đủ), nhanh hơn 1,3–1,9 giây.

## Dữ liệu (khai báo theo Điều 12.4)
- Giá/review: crawl ngày 29/11/2026 từ Tiki (API công khai), Nguyễn Kim, websosanh (giá tham khảo) — chi tiết `dataset/README.md`.
- Hồ sơ tài chính: 3 hồ sơ **giả lập** (`finance.PERSONAS`), hiệu chỉnh theo thu nhập bình quân NSO Q3/2026. Không thu thập dữ liệu người dùng.
- Ví của tôi: người dùng tự nhập số liệu ví trong modal; chỉ 3 ô bắt buộc (thu nhập, số dư, ngày lương), phần còn lại nằm trong "Thêm chi tiết (không bắt buộc)"; số liệu chỉ nằm trong trình duyệt, gửi kèm từng câu hỏi, máy chủ không lưu (`POST /api/wallet/preview`); nút "Xoá ví" trong modal xoá số liệu khỏi trình duyệt. Ngoại lệ: lưu một món vào "chờ nguội" thì máy chủ giữ món, ngày lương và lý do (có thể có số của ví) tới khi người dùng xóa món. Tin riêng của @taichinh không được ghi vào bộ nhớ phiên.
- Soi link (`engine/src/momo_agent/linkcheck/data/`): `official_domains.json` (tên miền chính thức của Shopee, Lazada, Tiki, TikTok Shop, mỗi mục ghi nguồn; chỉ `shopee.vn` có nguồn bài báo, các mục khác Claude đề xuất, chưa kiểm bằng nút chia sẻ trong app), bản chụp Public Suffix List (publicsuffix.org, bản 2026-11-27, giấy phép MPL 2.0), `blocklist.json` và `domain_ages.json` trống có chủ ý. Dữ liệu giả cho test nằm ở `engine/tests/fixtures/linkcheck/` (chỉ tên miền `.example`), không vào sản phẩm. Code chuyển từ repo `momo-techday-2026` của Khuy ngày 01/12.
- Không dùng API/sandbox MoMo; không có thanh toán thật.

## Giới hạn MVP
- Khi tắt giá trực tiếp: chỉ ~150 sản phẩm đã crawl, giá Shopee chỉ là tham khảo qua websosanh. Khi bật: Shopee/Lazada qua momo-price-service, có thể bị captcha hoặc tạm dừng (thẻ ghi rõ), Shopee mặc định chỉ đọc trang tìm kiếm nên thường không có tên shop và review.
- Chưa có lịch sử giá → không bao giờ khuyên "chờ sale".
- Danh sách chờ nguội lưu bền trong SQLite, tách theo trình duyệt (mã ngẫu nhiên trong `localStorage`, gửi kèm `user_id`) và hồ sơ. Đây không phải đăng nhập: xóa dữ liệu trình duyệt là mất danh sách, ai biết mã thì đọc được; bản thật phải dùng tài khoản MoMo. Chưa gửi thông báo nhắc lại sau N ngày.
- Phiên chat lưu trong RAM của engine (`SESSIONS`).

## Tài sản có sẵn / công cụ
FastAPI, Anthropic Python SDK, Next.js 16, Tailwind 4. Code viết cùng Claude Code. Không dùng lại code từ dự án khác; riêng `engine/src/momo_agent/linkcheck/` chuyển từ repo `momo-techday-2026` của Khuy (commit đầu của repo đó ngày 29/11/2026; chờ Khuy xác nhận có dùng code viết trước cuộc thi không).
