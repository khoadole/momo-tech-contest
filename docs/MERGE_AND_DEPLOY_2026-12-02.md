# Gộp nhánh huy/bang-chung và chạy trên máy 84 (chuẩn bị 01/12, chờ Khuy cho phép)

Nhánh `huy/bang-chung` đi từ `main` e589df6 và `main` trên GitHub chưa đổi từ đó, nên gộp được kiểu fast-forward.
Chưa bước nào dưới đây được chạy: chỉ chạy khi Khuy đồng ý.

## 1. Gộp trên laptop

```bash
cd momo-tech-contest-soi-link
git fetch origin && git log --oneline origin/main -1     # còn là e589df6 thì fast-forward được
git checkout main && git merge --ff-only huy/bang-chung
cd engine && env -u ANTHROPIC_API_KEY uv run pytest -q  # 300 test (Windows thêm --with tzdata)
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
