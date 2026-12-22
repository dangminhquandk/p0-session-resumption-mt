# Chương 03. Đầu ra E4 và đối chiếu log hiện hành

> E4 đánh giá 24 ô chính, 48 ô ablation và 102 tổ hợp safety trên đủ 34 mutant × Z0/Z1/Z2. Lỗi N3 được phát lại bằng oracle độc lập tại đúng lịch và seed nhiễu. Log có 9.804 dòng E4 trên tổng 13.996 dòng. N3 vẫn xác nhận 102/102 lỗi và không có báo động giả trên golden.


## Kết quả E4, chuẩn hóa và xác nhận lỗi độc lập

Số dòng dưới đây không tính header.

| exp | rows |
| --- | --- |
| E1 | 814 |
| E2 | 316 |
| E3 | 3062 |
| E4 | 9804 |
| Tổng | 13996 |

Nguồn là [data/runs.csv](../../../data/runs.csv).

E4 ghi 9.804 dòng, gồm 24 ô chính × 400 lịch = 9.600 dòng và 34 mutant × ba mức nhiễu × hai cấp N0/N3 = 204 dòng safety. Các ô ablation không ghi thêm vào runs.csv. Tổng số phép chạy thực tế lớn hơn số dòng vì còn chạy cùng seed, đổi seed và phát lại witness.

### Schema và đầu ra

| file | rows | columns |
| --- | --- | --- |
| [tables/e4.csv](../../../tables/e4.csv) | 24 | 20 |
| [tables/e4_stats.csv](../../../tables/e4_stats.csv) | 24 | 21 |
| [tables/e4_safety_check.csv](../../../tables/e4_safety_check.csv) | 102 | 21 |
| [tables/e4_component_ablation.csv](../../../tables/e4_component_ablation.csv) | 48 | 26 |
| [tables/e4_component_stats.csv](../../../tables/e4_component_stats.csv) | 42 | 21 |
| [tables/e4_masking_summary.csv](../../../tables/e4_masking_summary.csv) | 4 | 11 |

### Báo động giả trên bản đúng

| oracle | noise_level | norm_level | n_schedules_total | false_alarms_total | false_alarm_rate | wilson_ci_low | wilson_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MR | Z0 | N0 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z0 | N1 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z0 | N2 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z0 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| MR | Z1 | N0 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z1 | N1 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z1 | N2 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z1 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| MR | Z2 | N0 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z2 | N1 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z2 | N2 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| MR | Z2 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z0 | N0 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z0 | N1 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z0 | N2 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z0 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z1 | N0 | 400 | 237 | 0.5925 | 0.5437 | 0.6396 |
| B2 | Z1 | N1 | 400 | 157 | 0.3925 | 0.3459 | 0.4412 |
| B2 | Z1 | N2 | 400 | 77 | 0.1925 | 0.1569 | 0.234 |
| B2 | Z1 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |
| B2 | Z2 | N0 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| B2 | Z2 | N1 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| B2 | Z2 | N2 | 400 | 400 | 1.0 | 0.9905 | 1.0 |
| B2 | Z2 | N3 | 400 | 0 | 0.0 | 0.0 | 0.0095 |

Mỗi ô có 200 lịch A và 200 lịch B. So sánh N0/N3 và leave-one-out trên cùng lịch dùng Exact McNemar ghép cặp với Holm và CI Newcombe. MR/B2 dùng lịch khác nhau nên có phép kiểm hai tỷ lệ riêng. DLD 10,4% là mức tham khảo bối cảnh, không phải kết quả chạy công cụ DLD gốc trên P0.

### Ablation theo thành phần

| oracle | noise_level | norm_profile | false_alarms_total | false_alarm_rate | flaky_env_resample_rate |
| --- | --- | --- | --- | --- | --- |
| MR | Z1 | N3_no_timestamps | 400 | 1.0 | 0.0 |
| MR | Z1 | N3_no_ids | 242 | 0.605 | 0.4825 |
| MR | Z1 | N3_no_tokens | 400 | 1.0 | 0.0 |
| MR | Z1 | N3_no_unordered | 166 | 0.415 | 0.4975 |
| MR | Z2 | N3_no_timestamps | 400 | 1.0 | 0.0 |
| MR | Z2 | N3_no_ids | 400 | 1.0 | 0.0025 |
| MR | Z2 | N3_no_tokens | 400 | 1.0 | 0.0 |
| MR | Z2 | N3_no_unordered | 390 | 0.975 | 0.04 |
| B2 | Z1 | N3_no_timestamps | 131 | 0.3275 | 0.385 |
| B2 | Z1 | N3_no_ids | 91 | 0.2275 | 0.3275 |
| B2 | Z1 | N3_no_tokens | 44 | 0.11 | 0.205 |
| B2 | Z1 | N3_no_unordered | 36 | 0.09 | 0.1225 |
| B2 | Z2 | N3_no_timestamps | 400 | 1.0 | 0.0 |
| B2 | Z2 | N3_no_ids | 400 | 1.0 | 0.0 |
| B2 | Z2 | N3_no_tokens | 400 | 1.0 | 0.0 |
| B2 | Z2 | N3_no_unordered | 51 | 0.1275 | 0.0575 |

MR/Z2 khi bỏ chuẩn hóa thứ tự hiện báo 390/400 = 97,50%, trước sửa là 387/400 = 97,50%. MR/Z1 cùng profile hiện 166/400 = 41,50%. Thêm quan sát trước retry làm thay đổi số lượt tiêu thụ RNG có trạng thái. Seed giữ nguyên nhưng một số mẫu nhiễu đổi, vì vậy phải đọc CSV mới.

### Safety trên đủ 102 tổ hợp

| noise_level | n_mutants | genuine_detected | masked_count | fault_masking_rate | masking_wilson_ci_high |
| --- | --- | --- | --- | --- | --- |
| Z0 | 34 | 34 | 0 | 0.0 | 0.1015 |
| Z1 | 34 | 34 | 0 | 0.0 | 0.1015 |
| Z2 | 34 | 34 | 0 | 0.0 | 0.1015 |
| ALL | 102 | 102 | 0 | 0.0 | 0.0363 |

Mỗi mutant được chạy ở Z0/Z1/Z2. N0 có thể báo lỗi chỉ vì nhiễu nên không được dùng làm ground truth. Ở lịch N3 phát hiện lỗi, code chạy golden cùng lịch/seed rồi chạy hợp đồng độc lập tương ứng, đối chiếu với sut/reference.py hoặc nghĩa vụ authorization/retry/JSON. Có ít nhất một trường vi phạm chung với oracle độc lập và golden không báo động thì mới gán genuine_detected=1. masked_by_n3 là phần bù của cờ này.

| mutant_id | noise_level | n3_runs_to_kill | independent_contract | independent_diff_fields | golden_same_sched_n3_fa | masked_by_n3 |
| --- | --- | --- | --- | --- | --- | --- |
| M01_A1 | Z0 | 1 | MR1 | personal_info.email | 0 | 0 |
| M01_A2 | Z0 | 2 | MR1 | dependents | 0 | 0 |
| M01_A3 | Z0 | 3 | MR1 | file_hash | 0 | 0 |
| M02_A | Z0 | 3 | MR1 | attachment_name;file_hash | 0 | 0 |
| M03_B | Z0 | 2 | MR1 | customer_balance;inventory_stock;items;total_amount | 0 | 0 |
| M04_A | Z0 | 5 | MR3 | owner | 0 | 0 |
| M04_B | Z0 | 4 | MR3 | cross_user_restore_allowed | 0 | 0 |
| M05_A | Z0 | 12 | MR4 | submission_ids;submitted_count | 0 | 0 |
| M05_B | Z0 | 9 | MR4 | customer_balance;inventory_stock;ledger_count;ledger_entry_ids;order_id | 0 | 0 |
| M06_A | Z0 | 5 | MR3 | cross_user_restore_allowed | 0 | 0 |
| M06_B | Z0 | 4 | MR3 | alt_device_restore_rejected | 0 | 0 |
| M07_A | Z0 | 1 | MR1 | current_step;final_record;record_id;submission_ids;submitted_count;unordered_tags | 0 | 0 |

Bảng minh họa 12/102 dòng. Mở CSV liên kết để xem toàn bộ dữ liệu.

Bảng CSV còn có independent_clock_seed và independent_noise_seed để tái lập. Cột independent_contract ghi kịch bản MR tương ứng, nhưng checker được gọi là hàm SPEC độc lập, không gọi bộ MR để tự xác nhận. Trong runs.csv, N0 dùng n0_sched và N3 dùng kill_sched nên cut_k và n_interrupts được ghi đúng cho cả hai.

### Phạm vi diễn giải

N3 không có báo động giả trên 400 lịch của mỗi ô và xác nhận được 102/102 lỗi trong tập đánh giá. Điều này không chứng minh không che khuất mọi lỗi ngoài tập mutant. Tập nhiễu có từ vựng đóng và hai workflow là mô hình đơn tác nhân, chưa mô hình hóa đầy đủ mạng, trình duyệt hay concurrency.

```bash
make e4
make check
```
