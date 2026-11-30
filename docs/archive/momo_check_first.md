# Góp ý và một số câu hỏi sau khi đọc kế hoạch

Em đã đọc kỹ kế hoạch và thấy ý tưởng làm phòng chat thẩm định trước khi mua khá hợp đề. Tuy nhiên từ hôm nay (28/11) chỉ còn 5 ngày là tới hạn nộp 03/12, nên em có vài ý tưởng muốn đề xuất lại cho gọn, nhanh và thực tế hơn, kèm một số chỗ chưa rõ muốn chốt luôn trước khi bắt tay vào code.

## 1. Không nên gồng đủ 3 agent, đặc biệt nên bỏ vai Agent Thanh toán

- Đề thi chỉ yêu cầu AI là thành phần cốt lõi chứ không bắt buộc phải làm multi-agent hay đủ 3 trợ lý. Cố làm đủ 3 agent trong 5 ngày sẽ bị chậm ở cả hai mặt: tốn công chuẩn bị dữ liệu riêng và debug qua 2 vòng, đồng thời lúc giám khảo bấm thử có thể phải đợi 12-20 giây mỗi lần dán link.
- Riêng vai Agent Thanh toán, em nghĩ nên bỏ vai LLM đi tranh luận, chỉ giữ lại phần tính giá và gọi link thanh toán MoMo sandbox bằng code/tool vì:
  - Tính voucher, hoàn tiền, trả góp 0%, phí ẩn hay gọi API thanh toán vốn là việc tính toán cố định của code, không cần LLM đóng vai để tranh luận.
  - Nếu không có dữ liệu khuyến mãi thật hoặc không dựng mock DB đủ kỹ, LLM đóng vai này rất dễ tự bịa mã giảm giá hoặc chỉ nói mấy câu chung chung cho có.
  - Góc phản biện của vai này yếu nhất, không tạo được thế đối trọng rõ như Mua sắm (soi sản phẩm, bắt lừa đảo) và Tài chính (giữ ngân sách).
  - Bỏ vai này giúp đỡ khoảng 1/3 công làm dữ liệu, debug và thời gian chờ; phần kiểm tra ưu đãi vẫn gộp được sang phe ủng hộ mua.
- Em đề xuất mình cân nhắc chuyển sang một trong hai hướng gọn hơn:
  - Hướng 1 (2 agent đối đầu + tool code): Một phe ủng hộ mua (xem sản phẩm có hợp nhu cầu không + tổng hợp ưu đãi) đối đầu với phe kéo phanh (soi dấu hiệu lừa đảo + giữ ngân sách, tiết kiệm). Phần tính giảm giá và tạo link thanh toán giao cho code xử lý. Cách này vẫn giữ được điểm hay là phản biện và phơi bày đánh đổi nhưng nhẹ hơn nhiều.
  - Hướng 2 (1 agent mạnh + bộ tool ngay từ đầu): Tập trung làm thật tốt phần đọc link/ảnh, bắt bẫy lừa đảo, đối chiếu ngân sách rồi trả ra Thẻ Quyết Định có 3 góc nhìn. Cách này chạy nhanh, ổn định và dễ hoàn thiện đẹp kịp trong 5 ngày.
  - Nếu đội vẫn muốn giữ đủ 3 agent như bản đầu thì cần chốt ngay nguồn dữ liệu riêng cho vai Thanh toán để nó không bị nhạt.

## 2. Điều phối phía sau nên dùng code cứng, không thêm LLM quản lý

- Em thấy không nên thêm một LLM agent thứ 4 đứng ra điều phối lượt nói, vì sẽ tăng độ trễ, dễ kẹt luồng khi giám khảo tự test, và LLM làm quản lý thường có xu hướng hòa giải làm mất phần bất đồng giữa các vai.
- Cách hợp lý hơn là dùng code cứng điều khiển toàn bộ luồng (chạy song song vòng đầu, kiểm tra điều kiện cắt sớm, rồi mới cho phản biện 1 lượt nếu cần), sau đó chỉ gọi 1 lần LLM ở bước cuối để gom ý kiến các vai thành Thẻ Quyết Định theo đúng cấu trúc.

## 3. Giao diện cần gọn, vì người dùng sẽ ngại đọc bot chat dài với nhau

- Lúc sắp mua đồ, người dùng chỉ muốn biết nhanh trong vài giây là shop có đáng tin không, có bị mua hớ không và ví có chịu nổi không, chứ ít ai kiên nhẫn đọc 5-6 đoạn tin nhắn bot cãi qua lại.
- Em đề xuất hiển thị thẳng Thẻ Quyết Định ra chính (gồm kết luận chốt, mỗi vai tóm gọn 1-2 dòng và làm nổi bật chỗ bất đồng). Nguyên văn cuộc tranh luận giữa các agent gom vào một khung thu gọn để ai muốn kiểm chứng mới bấm mở ra xem, vẫn giữ `@mention` nếu người dùng muốn hỏi sâu thêm từng vai.
- Với đơn nhỏ (ví dụ dưới 500k) hoặc link dính cờ đỏ lừa đảo rõ ràng ngay vòng đầu, mình cho cắt thẳng sang Thẻ Quyết Định luôn, bỏ qua vòng phản biện cho đỡ tốn thời gian chờ.
- Ngoài màn hình chính nên đặt sẵn 2-3 hồ sơ tài chính mẫu và vài link sản phẩm có cài bẫy để giám khảo bấm 1 phát là thử được ngay, không phải mất công tự nhập thu nhập hay đi tìm link.

## 4. Vài chỗ kỹ thuật và phân công cần chốt trước khi làm

- Mình chốt bỏ hẳn hướng làm giống Grok để tự đặt tên, làm giao diện và luồng riêng (tránh vướng luật thi) đúng không?
- Nguồn dữ liệu để tìm hàng tương đương rẻ hơn, kiểm tra shop/domain giả và kiểm tra voucher/trả góp sẽ gọi API/tìm kiếm thật hay tự dựng một bộ dữ liệu giả lập sẵn?
- Khi giám khảo dán link Shopee/Lazada thật mà bị chặn scraper, mình chốt fallback bằng ảnh chụp màn hình + VLM (kèm các link mẫu có sẵn) hay có thuê dịch vụ scraper trả phí?
- Cổng MoMo sandbox hiện đã có tài khoản merchant test chưa, và giám khảo có trả thử được luôn trên web hay bắt buộc cài app MoMo Test? Nếu chưa có hoặc vướng app thì mình chốt làm màn hình thanh toán mô phỏng luôn cho kịp 03/12 nhé?
- Mình chốt dùng model LLM/VLM nào, giới hạn chi phí API tới hết 11/12 khoảng bao nhiêu và deploy bằng stack nào?
- Đội có dùng lại code từ dự án cũ nào (như `rebuild-notebookLM`) để khai báo đúng mục Tài sản có sẵn trong README không?
- Chốt lại phân công cho từng người (Frontend, Backend/Agent, slide 10 trang, hướng dẫn 1 trang A4, video 3 phút, tìm số liệu thị trường mua sắm online ở Việt Nam) và mốc nộp nội bộ lúc 12h trưa ngày 03/12 luôn không?
