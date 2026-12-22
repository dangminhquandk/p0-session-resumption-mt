# Kiểm toán bổ sung P0 — 22/12/2026

## Phạm vi và trạng thái

- Nhánh: `fix/pre-deadline-audit`
- Commit kiểm toán: `e7eba5a`
- Chỉ thêm báo cáo này; không sửa code, dữ liệu hay cấu hình.

## Lệnh đã chạy

`make check`, `make test` (79/79), `make mr1`, `make pilot`, `make audit-mutants`, `make e1`, `make e2`, `make e3`, `make e4`, `make stress-e1` (106.165 checks, 0 lỗi), và `make stress-e3` (30/30 seed) đều PASS. Paper và supplementary biên dịch được 8 trang bằng TinyTeX. `make package` thất bại trong thư mục repo hiện tại vì Makefile hard-code tên thư mục `p0-session-resumption-mt-gh`; ZIP bên ngoài hiện có không đồng bộ với HEAD.

## Lỗi đã tái hiện

### P1 — Có thể tạo duplicate order cùng `op_id` nhưng không có ledger entry

` sut/inspection.py:41` chỉ kiểm tra chiều ledger-entry → order; `sut/sqlite_ledger.py:289` chỉ quan sát order mới nhất. Với Workflow B, seed 42, chèn thêm một dòng `orders` khác `order_id` nhưng cùng `op_id` và không có ledger row: DB có 2 orders/1 ledger entry, nhưng MR1–MR5, B5 và independent oracle đều không báo lỗi. Điều này làm yếu tuyên bố exactly-once/multiplicity.

### P1 — Retry lần hai có thể nhân đôi tác động sau khi khóa bị thay đổi

Sau retry đầu tiên, đổi `op_id` trong backend rồi gọi `replay_effect()` lần nữa: Workflow A ghi 1 rồi 2 record; Workflow B ghi 1 rồi 2 ledger entries. MR4 và oracle chỉ thử một retry nên đều không tạo witness. Cần kiểm tra tính toàn vẹn khóa và chuỗi retry dài hơn nếu paper khẳng định chống tác động lặp tổng quát (`mr/relations.py:858`, `mut/independent_oracle.py:331`).

### P1 — MR3/oracle bỏ sót quyền truy cập trên `alt_device_id`

Các kiểm tra ở `mr/relations.py:721` và `mut/independent_oracle.py:286` bao phủ `device_id` và `other_device_id`, nhưng không bao phủ `alt_device_id`. Mutant cho phép user khác khôi phục trên alt device không bị phát hiện, dù paper nói mọi `u' != u` trên mọi thiết bị phải bị từ chối.

### P1 — N3 vẫn che giá trị ID không hợp lệ `0` và `False`

` sut/inspection.py:74` dùng điều kiện truthy trước khi kiểm tra tham chiếu; `mr/normalize.py:35` sau đó chuẩn hóa ID. `order_id=0` hoặc `False` (tương tự `invoice_no=False`) làm MR, B5 và oracle đi qua, trong khi bản ghi tham chiếu không hợp lệ. Trường `confirmed=True` so với `1` hiện đã bị bắt đúng bằng comparator chặt kiểu JSON.

### P2 — Independent oracle chỉ kiểm tra chuỗi 2 cut cho MR2

`mut/independent_oracle.py:403` chỉ tạo chain `[cut_i, cut_j]`, trong khi MR2 hỗ trợ 2 hoặc 3 interruptions. Mutant từ chối lần restore thứ ba bị MR2 phát hiện nhưng oracle không tạo witness. Bộ lọc không tự động kết luận equivalent, nhưng tuyên bố bao phủ độc lập bị giới hạn.

### P2 — Oracle ném exception thay vì trả contract violation với danh sách null

Đặt `ledger_entry_ids=None` hoặc `submission_ids=None` làm `sut/inspection.py:85,102` ném `TypeError: 'NoneType' object is not iterable`. Đầu ra sai nên được báo là diff/violation, không làm dừng audit.

### P2 — Nhánh `has_dependents=True` ở top-level không nhất quán

`gen/cuts.py:41` và `sut/reference.py:23` lấy cờ top-level, còn `sut/workflow_a.py:200` mặc định false nếu thiếu cờ bước 1. Input chỉ có `has_dependents=True` làm golden fail; các trường hợp cờ đầy đủ hoặc xung đột lại có hành vi khác. Cần chốt rõ schema hoặc dùng cùng một nguồn cờ.

## Vấn đề số liệu/tái lập cần xử lý

- E3 làm tròn kill-rate 4 chữ số trước khi tính AUC (`exp/e3.py:645,881`); ít nhất 6 ô per-seed lệch ở chữ số thứ sáu so với RTK trực tiếp. Kết luận không đổi nhưng nên tính từ số chưa làm tròn.
- E4 ghi p-value rất nhỏ thành `0.0` (`exp/e4.py:604`); nên ghi dạng `<1e-...` hoặc độ chính xác phù hợp.
- E3 chỉ golden-check S2 ở seed đầu (`exp/e3.py:751`); kiểm tra bổ sung 30 seed độc lập đều pass, nhưng pipeline chưa thể hiện điều đó.
- `make package` không chạy được từ tên thư mục repo; ZIP hiện tại khác HEAD 38 file và thiếu `tests/test_audit_regressions.py`.
- Các báo cáo Bottom-up/Top-down không có trên nhánh này; các bản từ `new_update` có 58 trích đoạn/số dòng lệch. README và một số summary còn số liệu cũ (ví dụ E2 280 record, E3 RTK 6.86).
- Paper/supplementary vẫn dùng placeholder tác giả (`First Author`, `author@institution.example`) — cần xác nhận là chủ ý ẩn danh.

## Kết luận và ảnh hưởng

Các lỗi P1 ảnh hưởng trực tiếp đến tuyên bố exactly-once, kiểm soát truy cập và độ bao phủ của oracle; nên sửa và chạy lại MR/oracle, mutant filtering, E2–E4 trước khi chốt bảng/kết luận. Các lỗi P2 và vấn đề đóng gói chủ yếu ảnh hưởng độ tin cậy tái lập và khả năng phát hiện lỗi biên. Các phép thử đã PASS không chứng minh các trường hợp trên không tồn tại; chúng chỉ xác nhận các đường dẫn hiện có trên tập đầu vào hiện tại.

## Kết quả xử lý bổ sung (22/12/2026)

- **P1-1 (duplicate order không có ledger entry):** Đã sửa `sut/inspection.py` kiểm tra hai chiều `orders ↔ ledger_entries` (`sqlite_order_missing_ledger`). Có test `test_duplicate_order_without_ledger_entry_caught`.
- **P1-2 (retry lần hai nhân đôi tác động):** Đã cập nhật `mr/relations.py` (`check_mr4`) và `mut/independent_oracle.py` (`_check_spec_idemp`) chạy 2 lần `replay_effect()` liên tiếp sau khi ghi nhận trạng thái trước retry. Có test `test_second_retry_duplication_caught_by_mr4_and_oracle`.
- **P1-3 (`MR3`/oracle thiếu `alt_device_id`):** Đã mở rộng kiểm tra user trái phép trên đủ 3 thiết bị `(device_id, alt_device_id, other_device_id)` trong `check_mr3` và `_check_spec_auth`. Có test `test_mr3_and_oracle_reject_other_user_on_alt_device`.
- **P1-4 (`N3` che ID falsy `0`/`False`):** Đã sửa `sut/inspection.py` kiểm tra `is not None and != ""` + `isinstance(..., str)` và sửa `mr/normalize.py` không chuẩn hóa ID khác `str`. Có test `test_n3_does_not_mask_falsy_non_string_ids_b` và `test_n3_does_not_mask_falsy_record_id_a`.
- **P2-1 (oracle độc lập chỉ test 2 cut cho MR2):** Đã bổ sung vòng lặp chuỗi 3 cut trong `mut/independent_oracle.py:find_independent_witness`. Có test `test_independent_oracle_catches_three_cut_mr2_fault`.
- **P2-2 (danh sách ID `None` gây `TypeError`):** Đã sửa `sut/inspection.py` báo `ledger_entry_id_dangling` / `submission_id_dangling` thay vì ném exception. Có test `test_null_id_lists_reported_as_violation_not_typeerror`.
- **P2-3 (`has_dependents=True` chỉ ở top-level):** Đã thống nhất `steps[1]["has_dependents"]` (mặc định `False`) và từ chối mâu thuẫn bằng `ValueError` ở cả `gen/cuts.py` và `sut/reference.py`. Có test `test_top_level_only_has_dependents_true_rejected`.
- **Số liệu / tái lập:**
  - `exp/e3.py`: tính `auc_seed` từ `cp_rates_raw` chưa làm tròn.
  - `exp/e4.py`: định dạng `_format_p` cho Family 2 (`MR_vs_B2_same_cell`) và Family 3 (`N3_vs_DLD_10_4_ref`), không còn p-value dương bị ghi `0.0` (`0` dòng `0.0` trong `tables/e4_stats.csv`).
  - `Makefile`: `package` dùng `REPO_NAME := $(notdir $(CURDIR))` để chạy được từ mọi tên thư mục repo.
  - Đã đồng bộ `README.md`, `docs/E2_Results_Summary.md`, `docs/E3_Results_Summary.md`, `docs/E2_Giai_Thich_Chi_Tiet.md`, `docs/E4_Giai_Thich_Chi_Tiet.md`, `paper/paper.tex`, `paper/supplementary.tex`.
  - Placeholder tác giả (`First Author`, `author@institution.example`) giữ nguyên có chủ đích phục vụ double-blind review.

