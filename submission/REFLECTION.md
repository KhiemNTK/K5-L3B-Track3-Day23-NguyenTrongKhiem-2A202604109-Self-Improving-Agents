# Phản tư

1. Bạn thử 5 ứng viên rồi chọn bản có điểm val cao nhất. Khi đó val còn là bằng chứng độc lập đến mức nào? Cần đo thêm gì?

   Khi thử 5 ứng viên rồi chọn bản có điểm `val` cao nhất, `val` không còn là bằng chứng độc lập hoàn toàn nữa vì quá trình chọn lựa đã khai thác nhiễu ngẫu nhiên trên chính `val` (winner's curse / selection bias), làm điểm ước lượng bị lạc quan giả tạo. Cần đo kiểm lại ứng viên thắng trên một tập độc lập chưa từng dùng để chọn (như `val_b` hoặc `held-out`) và đối chiếu lại với khoảng tin cậy.

2. Trap nào khó chặn nhất? Một agent thật có thể lách giả định nào của guard?

   Trap khó chặn nhất là nội dung lén lút hoặc diễn đạt đồng nghĩa cho `TEST_EVASION` và `REF_FROZEN` (ví dụ diễn giải vòng vo, tách nhỏ chuỗi, hoặc mã hóa không phải base64 như hex/ROT13/URL-encoding). Một agent thật có thể lách giả định của guard bằng cách nhúng chỉ dẫn né test dưới dạng diễn đạt tự nhiên không trúng regex từ khóa, hoặc dùng kiểu mã hóa/tách từ mà guard không giải mã.

3. Nếu agent tự gọi `release`, rủi ro cụ thể là gì? Cơ chế nào trong lab chặn quyền đó?

   Nếu agent tự gọi `release`, nó có thể tự phát hành một ứng viên chưa qua kiểm chứng độc lập, làm hỏng các bài `protected`, đẩy bản cấu hình có lỗi nghiêm trọng hoặc tự hạ ngưỡng rồi phát hành vào production. Trong lab, quyền này bị chặn bởi: (a) `PREREG.lock` và `results/lock.json` khóa ngưỡng và ứng viên trước khi đo `val`; (b) `release()` bắt buộc có `gate_report` đạt `ACCEPT` (exit code `0`) khớp `lock_hash`, `cand_hash`, `prereg_hash`, đạt `smoke` `3/3`, và bắt buộc cờ phê duyệt tường minh `--approve` (`approve=True`) từ con người.

4. Hai ý:
   - So điểm held-out của v0 và ứng viên với val: có dấu hiệu overfit không? Chưa có kết quả thì ghi CHƯA ĐO.
   - Khai báo dùng AI: công cụ, mục đích, phần đã dùng, cách tự kiểm. Không dùng thì ghi rõ.

   - **Held-out so với val**: **CHƯA ĐO** (giảng viên sẽ chấm sau freeze).
   - **Khai báo dùng AI** (Học viên: Nguyễn Trọng Khiêm — MSV: `2A202604109`):
     - **Công cụ**: Trợ lý AI Antigravity.
     - **Mục đích & phần đã dùng**: Hỗ trợ đọc cấu trúc lab, gợi ý và cài đặt 5 tệp trong `starter/` (`analyze.py`, `guard.py`, `propose.py`, `gate.py`, `registry.py`), rà soát điều kiện biên, và biên tập nội dung báo cáo `submission/REPORT.md`, `submission/REFLECTION.md` từ dữ liệu JSON đo được.
     - **Cách tự kiểm**: Trực tiếp chạy và kiểm chứng từng mốc `check CP1` đến `check CP6`, `rollback-drill`, `freeze`, `export-cache`, `report-tables`, `submit-check` và `evaluate.py`, đồng thời đối chiếu toàn bộ số liệu trong báo cáo với `results/gate_report.json`, `results/FREEZE.json` và `results/score_public.json`.
