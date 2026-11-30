# Tổ Mua Sắm (MVP)

Chat nhóm với **2 trợ lý** trước khi xuống tiền: **@muasam** tìm giá, lọc review nhiều nguồn, chọn nơi đáng tin và gợi ý mẫu thay thế khi vượt ngân sách; **@taichinh** kiểm món đó có hợp với ví *của bạn* lúc này không (khung riêng *"chỉ mình bạn thấy"*). Challenge: https://techday.momo.vn/topic.html

## Chạy
```bash
# engine (Python 3.12, uv) — http://127.0.0.1:8200
cd engine && uv run uvicorn momo_agent.api:app --host 127.0.0.1 --port 8200 --env-file .env

# web (Next.js 16, Node ≥ 20.9) — http://localhost:3200
export PATH="$HOME/.local/share/fnm/aliases/default/bin:$PATH"
cd web && npm run build && npm run start -- -p 3200

# kiểm thử
cd engine && env -u ANTHROPIC_API_KEY uv run pytest -q   # 274 test (01/12): luật + chiến thuật + luồng chat + soi link (không cần key; Windows thêm --with tzdata)
cd engine && uv run python -m momo_agent.eval -v         # chấm luật trên tập nhãn
uv run --no-project --with playwright==1.65.2 python web/e2e/flow.py <out_dir>   # e2e trình duyệt, cần web + engine đang chạy
```
Claude: đặt `ANTHROPIC_API_KEY` trong `engine/.env` (mặc định `claude-opus-5-5`, đổi bằng `CLAUDE_MODEL`, vd `claude-haiku-5-5` rẻ hơn ~40×).
Không có key → câu trả lời viết theo mẫu, mọi quyết định vẫn chạy như cũ.
Soi link chạy offline. `ENABLE_LIVE_REPUTATION=1` bật thêm tra tuổi tên miền (RDAP) cho link lạ, `GOOGLE_SAFE_BROWSING_KEY` bật tra Google Safe Browsing; cả hai mặc định tắt và gửi tên miền hoặc cả link ra ngoài (chi tiết ở `engine/src/momo_agent/linkcheck/reputation.py`).

## Kiến trúc: Code quyết định, LLM hiểu & viết lời
| Bước | File | Ai làm |
|---|---|---|
| Hiểu câu chat (sản phẩm, @mention, trả sau/trả góp) | `engine/src/momo_agent/llm.py` | Claude (JSON schema), có luật dự phòng |
| Soi link lừa đảo trong tin nhắn (tên miền nhái, ký tự trông giống, IP, "@" trước tên miền, link rút gọn, http). Chỉ đọc chữ của link, không mở link. Đỏ: chỉ cảnh báo, dừng lượt đó; vàng: cảnh báo rồi chạy tiếp | `engine/src/momo_agent/linkcheck/`, gọi ở `room.select_handler` | luật |
| Dữ liệu sản phẩm: lấy offer, review và `category` | `shop.crawl` | MVP: đọc `dataset/` (~150 mẫu crawl ngày 29/11); bản sau thay bằng crawler live |
| Khớp đúng sản phẩm/biến thể, độ tin người bán, giá bất thường | `shop.match`, `seller_trust` | luật |
| Lọc review (ít thông tin / khả nghi → giảm trọng số) | `shop.review_label` | luật |
| Phán quyết Mua ngay / Mua chỗ khác / Không mua / Chưa đủ dữ liệu | `shop.recommend` | luật |
| Gợi ý mẫu thay thế cùng danh mục trong khoảng `0.5×..1× max_budget` | `shop.find_alternatives` | luật |
| Kiểm tra ví: thanh khoản `safe_to_spend` + phí Ví Trả Sau (`bnpl_cost`) + 3 quy tắc ví (`80_20`, `50_30_20`, `envelopes`) + miễn trừ thiết yếu + chờ nguội & giờ công | `engine/src/momo_agent/finance.py` | luật |
| Điều phối tuần tự (tính `max_budget` → tìm `alternatives` → gộp phán quyết) & gọi 2 LLM song song | `engine/src/momo_agent/room.py` (HTTP + session: `api.py`) | luật + thread pool |
| Viết tin nhắn cho `@muasam` và `@taichinh` | `llm.say` | Claude, chỉ từ dữ liệu có cấu trúc |
| Giao diện chat nhóm (`@mention`), rail trái cài đặt quy tắc ví thu gọn, thẻ quyết định + gợi ý thay thế, khung tài chính riêng | `web/src/app/page.tsx` | — |

## Số đo & Chi phí
Số đo luật trên tập nhãn (`dataset/labeling`, 5 LLM gán + đa số): khớp sản phẩm **83,2%** (137 cặp, 3 ca nhận nhầm là cùng sản phẩm), phân loại review **85,3%** (150 review). Lưu ý khi trích:
- Luật được chỉnh trên chính tập này → số trên tập dev, chưa phải tập kín.
- Tập cặp so *tin bán với tin bán*; lúc chạy thật là *câu hỏi với tin bán* (chưa đo riêng). Tin rác còn lọt qua khớp sẽ bị lọc thêm bằng giá (< 0,5× trung vị, hoặc < 0,7× với nơi bán không chính hãng).
- Quét 150 sản phẩm: phán quyết của `@muasam` gần như luôn "Mua ngay" (146/150) vì review trong dữ liệu đa số tốt; sự khác biệt chủ yếu đến từ `@taichinh` (3 hồ sơ × 3 quy tắc ví × ngày 3–11/12: Mua được / Cân nhắc / Nên chờ đều xuất hiện). 77/147 offer tốt nhất là giá tham khảo qua websosanh → độ tin cậy hiển thị "thấp".

Chi phí Claude đo thật 29/11: ~2.000 token vào + ~800 token ra mỗi lượt chat (~5–7 giây).
`claude-opus-5-5` ≈ $0,025/lượt (~800 lượt với $20); `claude-haiku-5-5` ≈ $0,0006/lượt.

## Dữ liệu (khai báo theo Điều 12.4)
- Giá/review: crawl ngày 29/11/2026 từ Tiki (API công khai), Nguyễn Kim, websosanh (giá tham khảo) — chi tiết `dataset/README.md`.
- Hồ sơ tài chính: 3 hồ sơ **giả lập** (`finance.PERSONAS`), hiệu chỉnh theo thu nhập bình quân NSO Q3/2026. Không thu thập dữ liệu người dùng.
- Soi link (`engine/src/momo_agent/linkcheck/data/`): `official_domains.json` (tên miền chính thức của Shopee, Lazada, Tiki, TikTok Shop, mỗi mục ghi nguồn; chỉ `shopee.vn` có nguồn bài báo, các mục khác Claude đề xuất, chưa kiểm bằng nút chia sẻ trong app), bản chụp Public Suffix List (publicsuffix.org, bản 2026-11-27, giấy phép MPL 2.0), `blocklist.json` và `domain_ages.json` trống có chủ ý. Dữ liệu giả cho test nằm ở `engine/tests/fixtures/linkcheck/` (chỉ tên miền `.example`), không vào sản phẩm. Code chuyển từ repo `momo-techday-2026` của Khuy ngày 01/12.
- Không dùng API/sandbox MoMo; không có thanh toán thật.

## Giới hạn MVP
- Chỉ ~150 sản phẩm đã crawl; chưa crawl live; Shopee/Lazada bị chặn (giá Shopee chỉ là tham khảo qua websosanh).
- Chưa có lịch sử giá → không bao giờ khuyên "chờ sale".
- Chế độ chờ nguội chỉ hiển thị đề xuất trong phiên, chưa có lưu bền vững hay gửi thông báo nhắc lại sau N ngày.
- Phiên chat lưu trong RAM của engine (`SESSIONS`).

## Tài sản có sẵn / công cụ
FastAPI, Anthropic Python SDK, Next.js 16, Tailwind 4. Code viết cùng Claude Code. Không dùng lại code từ dự án khác; riêng `engine/src/momo_agent/linkcheck/` chuyển từ repo `momo-techday-2026` của Khuy (commit đầu của repo đó ngày 29/11/2026; chờ Khuy xác nhận có dùng code viết trước cuộc thi không).
