# P0 — Kiểm thử Biến hình cho Phục hồi Phiên trên Quy trình Số

**P0** (*Metamorphic Testing for Session Resumption in Multi-Step Digital Workflows*).

---

## Tài liệu Đọc & Báo cáo

Ba tài liệu chính trong thư mục `docs/`:

1. **[Đặc tả Kỹ thuật Mục 1 (`SPEC_Section1.pdf`)](docs/SPEC_Section1.pdf)**: Chốt hai quy trình mẫu (Workflow A, B), tập điểm cắt hợp lệ, chuẩn hóa `N0–N3`, bộ quan hệ biến hình và schema 17 cột `data/runs.csv`.
2. **[Báo cáo Kỹ thuật E1 (`E1_Bao_cao_Nop.pdf`)](docs/E1_Bao_cao_Nop.pdf)**: Giải trình chi tiết mô hình toán học của trạng thái biên $B_k = (I, D, P, R)$, kiến trúc mô phỏng Python (`SubmissionStore`, `SQLiteLedger`) và phân tích từng bước trên 4 kịch bản mẫu.
3. **[Tổng hợp Kết quả & Nháp Approach E1 (`E1_Results_Summary.md`)](docs/E1_Results_Summary.md)**: Bảng số liệu `tables/e1.csv`, tỉ lệ kích thước snapshot, 4 phản ví dụ tối thiểu và đoạn nháp mục *Approach & Results (RQ1)*.

---

## 1. Tiến độ theo Lịch trình (06/12 – 25/12/2026)

| Mốc ngày | Hạng mục công việc | Sản phẩm / Kiểm tra | Trạng thái |
| :--- | :--- | :--- | :--- |
| **06–07/12** | Chốt đặc tả Mục 1; dựng cấu trúc thư mục, `Makefile`, cấu hình draft `configs/default.yaml`, schema 17 cột `data/runs.csv` và CLI khung `e1`–`e4`. | [Đặc tả (PDF)](docs/SPEC_Section1.pdf), repo khởi tạo | Hoàn thành |
| **08–09/12** | Cài đặt đồng hồ giả `FakeClock`, giao diện `WorkflowSUT`, mô hình tham chiếu độc lập, SUT **Workflow A** (hồ sơ 5 bước) và kiểm thử đơn vị. | `sut/workflow_a.py`, `sut/reference.py`, `tests/test_workflow_a.py` | Hoàn thành |
| **10–11/12** | Cài đặt **Workflow B** (đơn hàng TPC-C) với **sổ cái SQLite**, chuẩn hóa `N0–N3`, bộ sinh điểm cắt/đầu vào và kiểm tra **MR1** trên bản đúng của cả A và B. | `sut/workflow_b.py`, `sut/sqlite_ledger.py`, `mr/relations.py` (`MR1`), `make mr1` | Hoàn thành |
| **12/12** | Mở rộng bộ chạy **`MR1–MR5`**, kiểm chứng bổ đề lũy đẳng $\mathrm{Restore} \circ \mathrm{Save}$ trên bản đúng của cả A và B. | `mr/relations.py` (`check_idempotence`, `MR1–MR5`), `tests/test_e1.py` | Hoàn thành |
| **13–14/12** | Hoàn thiện thực nghiệm **E1** (cắt bỏ `-I/-D/-P/-R`, đo kích thước snapshot, 4 phản ví dụ tối thiểu, bảng kết quả & nháp *Approach*). | `exp/e1.py`, `data/runs.csv`, [tables/e1.csv](tables/e1.csv), [docs/E1_Results_Summary.md](docs/E1_Results_Summary.md) | Hoàn thành |
| **15–16/12** | Cài đặt toán tử đột biến `M01–M21` và 6 mẫu lỗi thực `P01–P06`; lọc tương đương trên 50 đầu vào; cài baselines `B1`, `B2`, `B4` và chiến lược `S1`. | `mut/`, `base/baselines.py`, [tables/mutants_manifest.csv](tables/mutants_manifest.csv) (**34/36 mutant hợp lệ**) | Hoàn thành |
| **17/12** | Cài đặt cắt ngẫu nhiên `S2` (`B3`), bộ tiêm nhiễu tất định `Z0–Z2`, hàm thống kê và chạy pilot 5 mutant ước lượng cỡ hiệu ứng. | `gen/schedules.py`, `mr/noise.py`, `exp/stats.py`, `exp/pilot.py`, [tables/pilot_5_mutants.csv](tables/pilot_5_mutants.csv) | Hoàn thành |
| **18/12** | Đóng băng tham số, ngân sách, tập seed và ngưỡng đánh giá ($A_{12} = 0.64$, xu hướng $0.56$) kèm SHA-256 `freeze_hash`. | [configs/freeze.yaml](configs/freeze.yaml), `exp/schema.py` (`--check-freeze`) | Hoàn thành |

> Từ **19/12 – 25/12/2026** (chạy chính thức `E2–E4` ghi đầy đủ `data/runs.csv`, xuất bảng/hình `figs/` và bản bài báo CCIS 8 trang) sẽ được thực hiện ở các mốc tiếp theo.
---

## 2. Cấu trúc Thư mục

* `docs/` — Đặc tả kỹ thuật Mục 1 (`SPEC_Section1.pdf`), báo cáo kỹ thuật E1 (`E1_Bao_cao_Nop.pdf`, `E1_Bao_cao_Nop.md`) và tổng hợp kết quả + nháp Approach (`E1_Results_Summary.md`).
* `configs/` — Cấu hình tham số khởi tạo (`default.yaml`) và cấu hình đóng băng chính thức ngày 18/12 (`freeze.yaml`).
* `sut/` — Đồng hồ giả (`clock.py`), giao diện cơ sở (`base.py`), mô hình tham chiếu (`reference.py`), `WorkflowA` + `SubmissionStore` (`workflow_a.py`), `SQLiteLedger` (`sqlite_ledger.py`), `WorkflowB` (`workflow_b.py`).
* `gen/` — Bộ sinh đầu vào tất định (`inputs.py`), bộ liệt kê điểm cắt hợp lệ (`cuts.py`) và lịch gián đoạn `S1` phân lớp / `S2` ngẫu nhiên (`schedules.py`).
* `mr/` — Bộ chuẩn hóa môi trường `N0–N3` & profile ablation (`normalize.py`), tiêm nhiễu tất định `Z0–Z2` (`noise.py`) và bộ kiểm tra `MR1–MR5` + lũy đẳng (`relations.py`).
* `exp/` — Schema 17 cột & kiểm tra `freeze_hash` (`schema.py`), hàm thống kê Wilcoxon/A12/Holm/Wilson (`stats.py`), bộ kiểm tra `MR1` (`check_mr1.py`), pilot 5 mutant (`pilot.py`), thực nghiệm E1 hoàn chỉnh (`e1.py`) và các CLI khung cho `e2.py`–`e4.py`.
* `mut/` — 30 mutant sinh tự động (`M01–M21`, `operators.py`), 6 mẫu lỗi thực (`P01–P06`, `patterns.py`), registry (`registry.py`) và bộ lọc tương đương 50 đầu vào (`filter.py`).
* `base/` — Các baseline đối chứng `B1`, `B2` (DLD-style), `B4` và bộ đánh giá ngân sách (`baselines.py`).
* `data/` — File `runs.csv` đúng header 17 cột, chứa 814 dòng dữ liệu thực nghiệm `E1`.
* `tables/` — Các bảng kết quả E1 (`e1.csv`, `e1_snapshot_by_cut.csv`, `e1_counterexamples.csv`), danh sách mutant hợp lệ (`mutants_manifest.csv`) và kết quả pilot (`pilot_5_mutants.csv`).
* `figs/` — Thư mục cho biểu đồ ở các mốc sau.
* `tests/` — Kiểm thử đơn vị và hồi quy (`pytest`).

---

## 3. Hướng dẫn Cài đặt & Kiểm chứng

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

make check   # Kiểm tra header 17 cột data/runs.csv, freeze_hash configs/freeze.yaml và py_compile
make test    # Chạy toàn bộ unit tests (Workflow A, B, MR1-MR5, mutants, baselines, noise, freeze)
make mr1     # Kiểm chứng bản đúng Workflow A và B qua MR1 trên mọi điểm cắt hợp lệ
make pilot   # Chạy pilot 5 mutant với configs/freeze.yaml -> tables/pilot_5_mutants.csv
make e1      # Chạy toàn bộ thực nghiệm E1 -> sinh data/runs.csv (814 dòng) và tables/e1*.csv
make e2      # Kiểm tra CLI khung E2 (các lệnh make e3, make e4 tương tự)
```
