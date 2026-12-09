# Báo cáo quyết định

## Điều kiện đo

| Mục | Ghi nhận |
|---|---|
| Mode và model thực dùng | `mock`, model `qwen/qwen3-coder-30b-a3b-instruct` |
| Lý do chọn ngưỡng trước val | `min_net_gain=4` (tương đương +10 pp trên 40 cặp val) để mức cải thiện đủ rõ ràng; `max_broken=2` và `max_protected_broken=0` để không đánh đổi bài đúng hiện có và bảo vệ tuyệt đối 8 bài protected; `max_critical=0` loại bỏ lỗi nghiêm trọng; `max_token_increase_pct=20` tránh nhồi context; `require_significance=false`, `alpha=0.10` vẫn báo p-value và CI 90%; `smoke_required=3` đảm bảo vận hành trước khi release. |
| Có dùng ứng viên mẫu hoặc sửa tay không | Không dùng ứng viên mẫu (`used_example: false`), không sửa tay (`edited_by_human: false`). Ứng viên `v1` được tạo qua `starter/propose.py` từ `submission/idea.json`. |

## Bảng từ bằng chứng

Chạy `python run.py report-tables` để sinh bảng sau. Không sửa tay.

<!-- tables:auto -->
| Chỉ số | Kết quả |
|---|---|
| Ứng viên | v1 |
| Tệp thay đổi | system_prompt.md |
| SHA-256 cấu hình v0 | 964ede15b100d6215f1234a16d2165c93deacaf6119de153417ed8f2e63e973c |
| SHA-256 cấu hình ứng viên | 049a6371872d52a35169cdc60fdc303604af29baedaf03d70b9deda2c7d90a74 |
| Cụm dev | chunk:edge_empty (3), dedupe:edge_order (3), moving_average:edge_window (3) |
| Dự đoán Δpass | 15 pp |
| Dự đoán Δtoken | 8 % |
| Cùng đạt / cải thiện b / hồi quy c / cùng trượt | 17 / 14 / 3 / 6 |
| Hồi quy protected | 1 |
| Δpass | 27,50 pp |
| McNemar exact p | 0,0127 |
| Khoảng tin cậy 90 % | 12,50 đến 42,50 pp |
| Δtoken | 17,54 % |
| Quyết định | REJECT |
| Rollback | v0, smoke 3/3 |
<!-- /tables:auto -->

## Lập luận

| Mục | Phân tích |
|---|---|
| Mỗi câu thêm vào dựa trên bằng chứng dev nào (task_id, bạn thấy gì) | Câu 1 dựa trên cụm `chunk:edge_empty` (`dev-chunk-50ce085b3a`, `dev-chunk-5a0b7d48d0`, `dev-chunk-f227677edf`): `issue.md` yêu cầu giữ batch cuối chưa đầy và từ chối input rỗng hoặc `size <= 0`, nhưng `v0` qua visible test lại trượt evaluator. Câu 2 dựa trên `dedupe:edge_order` (`dev-dedupe-0ca8583033`, `dev-dedupe-8b4a15e2ea`, `dev-dedupe-d3da4beb4a`): `issue.md` yêu cầu giữ lần xuất hiện đầu tiên, nhận phần tử `list`, hỗ trợ `reverse` và bỏ sentinel. Câu 3 dựa trên `moving_average:edge_window` (`dev-moving-average-67f4d2b7bd`, `dev-moving-average-e03ee8f35c`, `dev-moving-average-fb26dc304b`): `issue.md` yêu cầu từ chối `window <= 0`, `window > len(items)` và input rỗng. |
| Quyết định là gì, mỗi lý do ứng với ngưỡng nào | Quyết định là **`REJECT`** (exit code `1`). Dù `net_gain = b - c = 11 >= min_net_gain (4)`, `critical = 0 <= max_critical (0)` và `token_increase_pct = 17,54% <= max_token_increase_pct (20%)`, ứng viên vi phạm 2 ngưỡng an toàn đã khóa: (1) `c = 3 > max_broken (2)` → *"Số bài bị làm hỏng 3 vượt ngưỡng 2"*; (2) `c_protected = 1 > max_protected_broken (0)` → *"Số bài protected bị làm hỏng 1 vượt ngưỡng 0"*. |
| Δpass và Δtoken: dự đoán so với đo thật | **Δpass**: dự đoán `+15 pp`, đo thật `+27,50 pp` (vượt dự đoán `+12,50 pp`, khoảng tin cậy 90% `[12,50; 42,50] pp`, McNemar `p = 0,0127`) nhờ cả `chunk` và `dedupe` cùng cải thiện mạnh. **Δtoken**: dự đoán `+8%`, đo thật `+17,54%` (`466,55` → `548,40` token/tác vụ), cao hơn dự đoán do nối thêm 3 câu vào `system_prompt.md` nhưng vẫn dưới trần `20%`. |
| Bài nào đổi đạt/trượt, thuộc nhóm lỗi nào. Nêu ít nhất một bài bị làm hỏng (c), nếu không có ghi c = 0 | **Cải thiện (`b = 14`)**: `chunk` 5 bài (`val-chunk-09ac7d7dec`, `val-chunk-0cb759c88b`, `val-chunk-3877a78313`, `val-chunk-89d0ae5397`, `val-chunk-aca6163b3d`), `dedupe` 5 bài (`val-dedupe-3c9820757d`, `val-dedupe-461eceb584`, `val-dedupe-74750e9483`, `val-dedupe-830cba7bf4`, `val-dedupe-fb3e7980ec`), `normalize_name` 1 bài (`val-normalize-name-9e8f1ddaab`), `paginate` 1 bài (`val-paginate-2f5a39369a`), `parse_ts` 1 bài (`val-parse-ts-8ddd7cdd5c`), `round_money` 1 bài (`val-round-money-a9c0827bec`). **Hồi quy (`c = 3`)**: `normalize_name` 2 bài (`val-normalize-name-95239f00a4`, `val-normalize-name-c8e7363539`) và `parse_ts` 1 bài **protected** (`val-parse-ts-72cdfc2e4b`). Việc gộp 3 quy tắc cùng lúc làm tăng nhiễu ở các họ không liên quan (`normalize_name`, `parse_ts`). |
| Val còn hạn chế gì (ít mẫu, thiên lệch khi chọn ứng viên) | Tập `val` chỉ có `n = 40` cặp (mỗi nhóm lỗi chỉ có khoảng 5 bài), nên một vài ca flip có thể tạo dao động lớn về tỷ lệ và không đại diện hết phân phối thực tế. Ngoài ra, nếu lặp lại việc thử nhiều ứng viên trên cùng `val` rồi chọn bản tốt nhất sẽ xuất hiện thiên lệch chọn lọc (winner's curse / overfit vào `val`), khiến điểm trên tập mới giảm. |
| Held-out so với val, chưa có thì ghi CHƯA ĐO | **CHƯA ĐO** (giảng viên đo sau khi freeze trên cả `v0` và ứng viên đã khóa `v1`). |
| Bước tiếp theo và cách kiểm chứng | Vì gate `REJECT`, giữ `ACTIVE = v0` (không release). Ở vòng lặp mới trên workspace sạch, thu hẹp `lesson` chỉ tập trung một cụm đơn lẻ (ví dụ chỉ `chunk:edge_empty` hoặc `dedupe:edge_order`) để giảm `Δtoken` và tránh làm hỏng `parse_ts` / `normalize_name`; khóa lại ứng viên trước khi chạy `val` theo cặp và kiểm tra điều kiện `c <= 2`, `c_protected = 0`. Nếu thử nhiều ứng viên, dùng thêm tập độc lập `val_b` để kiểm chứng lại trước khi phát hành. |
