# P0 — Kiểm thử Biến hình cho Phục hồi Phiên trên Quy trình Số

**P0** (*Metamorphic Testing for Session Resumption in Multi-Step Digital Workflows*).

---

## Tài liệu Đọc & Báo cáo

Hai tài liệu chính trong thư mục `docs/`:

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

> Từ **15/12 – 25/12/2026** (bộ đột biến `mut/`, baselines `base/`, `S2`, đóng băng `configs/freeze.yaml`, `E2–E4` và bản bài báo CCIS 8 trang) sẽ được bổ sung ở các mốc tiếp theo.
---

## 2. Cấu trúc Thư mục

* `docs/` — Đặc tả kỹ thuật Mục 1 (`SPEC_Section1.pdf`), báo cáo kỹ thuật E1 (`E1_Bao_cao_Nop.pdf`, `E1_Bao_cao_Nop.md`) và tổng hợp kết quả + nháp Approach (`E1_Results_Summary.md`).
* `configs/` — Cấu hình tham số khởi tạo (`default.yaml`).
* `sut/` — Đồng hồ giả (`clock.py`), giao diện cơ sở (`base.py`), mô hình tham chiếu (`reference.py`), `WorkflowA` + `SubmissionStore` (`workflow_a.py`), `SQLiteLedger` (`sqlite_ledger.py`), `WorkflowB` (`workflow_b.py`).
* `gen/` — Bộ sinh đầu vào tất định (`inputs.py`) và bộ liệt kê điểm cắt hợp lệ (`cuts.py`).
* `mr/` — Bộ chuẩn hóa môi trường `N0–N3` (`normalize.py`) và bộ kiểm tra `MR1–MR5` + lũy đẳng (`relations.py`).
* `exp/` — Schema 17 cột `runs.csv` (`schema.py`), bộ kiểm tra `MR1` (`check_mr1.py`), thực nghiệm E1 hoàn chỉnh (`e1.py`) và các CLI khung cho `e2.py`–`e4.py`.
* `mut/`, `base/` — Thư mục theo kiến trúc Mục 1.1 cho giai đoạn 15–16/12.
* `data/` — File `runs.csv` đúng header 17 cột, chứa 814 dòng dữ liệu thực nghiệm `E1`.
* `tables/` — Các bảng kết quả E1 (`e1.csv`, `e1_snapshot_by_cut.csv`, `e1_counterexamples.csv`).
* `figs/` — Thư mục cho biểu đồ ở các mốc sau.
* `tests/` — Kiểm thử đơn vị và hồi quy (`pytest`).

---

## 3. Hướng dẫn Cài đặt & Kiểm chứng

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

make check   # Kiểm tra header 17 cột data/runs.csv, configs/default.yaml và py_compile
make test    # Chạy toàn bộ unit tests (Workflow A, B, SQLite, MR1, schema)
make mr1     # Kiểm chứng bản đúng Workflow A và B qua MR1 trên mọi điểm cắt hợp lệ
make e1      # Chạy toàn bộ thực nghiệm E1 -> sinh data/runs.csv (814 dòng) và tables/e1*.csv
make e2      # Kiểm tra CLI khung E2 (các lệnh make e3, make e4 tương tự)
```
