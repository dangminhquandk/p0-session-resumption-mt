# P0 — Kiểm thử Biến hình cho Phục hồi Phiên trên Quy trình Số

Kho lưu trữ cho mốc bàn giao **06/12 – 11/12/2026** theo kịch bản nghiên cứu **P0** (*Metamorphic Testing for Session Resumption in Multi-Step Digital Workflows*).

---

## 1. Tiến độ theo Lịch trình (06/12 – 11/12/2026)

| Mốc ngày | Hạng mục công việc | Sản phẩm / Kiểm tra | Trạng thái |
| :--- | :--- | :--- | :--- |
| **06–07/12** | Chốt đặc tả Mục 1; dựng cấu trúc thư mục, `Makefile`, cấu hình draft `configs/default.yaml`, schema 17 cột `data/runs.csv` và CLI khung `e1`–`e4`. | [Đặc tả 2 trang (PDF)](docs/SPEC_Section1.pdf), [Markdown](docs/SPEC_Section1.md), repo khởi tạo | Hoàn thành |
| **08–09/12** | Cài đặt đồng hồ giả `FakeClock`, giao diện `WorkflowSUT`, mô hình tham chiếu độc lập, SUT **Workflow A** (hồ sơ 5 bước) và kiểm thử đơn vị. | `sut/workflow_a.py`, `sut/reference.py`, `tests/test_workflow_a.py` | Hoàn thành |
| **10–11/12** | Cài đặt **Workflow B** (đơn hàng TPC-C) với **sổ cái SQLite**, chuẩn hóa `N0–N3`, bộ sinh điểm cắt/đầu vào và kiểm tra **MR1** trên bản đúng của cả A và B. | `sut/workflow_b.py`, `sut/sqlite_ledger.py`, `mr/relations.py` (`MR1`), `make mr1` | Hoàn thành |

> Các hạng mục từ **12/12 – 25/12/2026** (`MR2–MR4`, lemma lũy đẳng, E1 đầy đủ, bộ đột biến `mut/`, baselines `base/`, đóng băng `configs/freeze.yaml`, E2–E4 và bản bài báo CCIS 8 trang) chưa đến hạn và sẽ được bổ sung ở các mốc tiếp theo.

---

## 2. Cấu trúc Thư mục

* `docs/` — Đặc tả kỹ thuật Mục 1 bản 2 trang (`SPEC_Section1.pdf`, `SPEC_Section1.tex`, `SPEC_Section1.md`).
* `configs/` — Cấu hình tham số khởi tạo (`default.yaml`).
* `sut/` — Đồng hồ giả (`clock.py`), giao diện cơ sở (`base.py`), mô hình tham chiếu (`reference.py`), `WorkflowA` + `SubmissionStore` (`workflow_a.py`), `SQLiteLedger` (`sqlite_ledger.py`), `WorkflowB` (`workflow_b.py`).
* `gen/` — Bộ sinh đầu vào tất định (`inputs.py`) và bộ liệt kê điểm cắt hợp lệ (`cuts.py`).
* `mr/` — Bộ chuẩn hóa môi trường `N0–N3` (`normalize.py`) và bộ kiểm tra `MR1` (`relations.py`).
* `exp/` — Schema 17 cột `runs.csv` (`schema.py`), bộ kiểm tra mốc 11/12 (`check_mr1.py`), và các CLI khung cho `e1.py`–`e4.py`.
* `mut/`, `base/` — Thư mục giữ chỗ theo kiến trúc Mục 1.1 cho giai đoạn 15–16/12.
* `data/` — File `runs.csv` đã khởi tạo đúng header 17 cột (chưa ghi dữ liệu thực nghiệm).
* `tables/`, `figs/` — Thư mục giữ chỗ cho bảng và hình ở các mốc sau.
* `tests/` — Kiểm thử đơn vị và kiểm thử mốc 11/12 (`pytest`).

---

## 3. Hướng dẫn Cài đặt & Kiểm chứng Tái lập

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

make check   # Kiểm tra header 17 cột data/runs.csv, configs/default.yaml và py_compile
make test    # Chạy toàn bộ unit tests (Workflow A, B, SQLite, MR1, schema)
make mr1     # Kiểm chứng bản đúng Workflow A và B qua MR1 trên mọi điểm cắt hợp lệ
make e1      # Kiểm tra CLI khung E1 (các lệnh make e2, e3, e4 tương tự)
```
