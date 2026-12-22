# P0 — Kiểm thử Biến hình cho Phục hồi Phiên trên Quy trình Số

**P0** (*Metamorphic Testing for Session Resumption in Multi-Step Digital Workflows*).

> **Lưu ý đồng bộ sau kiểm toán 22/12/2026:** Số liệu chuẩn hiện hành nằm ở `paper/`, `tables/`, `data/runs.csv` (`13,996` bản ghi: `E1=814, E2=316, E3=3,062, E4=9,804`) và `docs/E*_Results_Summary.md`. Các tài liệu giải phẫu trong `docs/Bottom-up/` và `docs/Top-down/` là bản tham khảo snapshot từ trước vòng sửa kiểm toán 22/12.

---

## Tài liệu Đọc & Báo cáo

Bản thảo bài báo chính nằm tại **[paper/paper.pdf](paper/paper.pdf)** (8 trang CCIS, kèm mã nguồn [paper/paper.tex](paper/paper.tex)) và tài liệu bổ sung tại **[paper/supplementary.pdf](paper/supplementary.pdf)** ([paper/supplementary.tex](paper/supplementary.tex)). Toàn bộ các tệp tài liệu kỹ thuật hỗ trợ trong thư mục `docs/`:

1. **[Đặc tả Kỹ thuật Mục 1 (`SPEC_Section1.pdf`)](docs/SPEC_Section1.pdf)**: Chốt hai quy trình mẫu (Workflow A, B), tập điểm cắt hợp lệ, chuẩn hóa `N0–N3`, bộ quan hệ biến hình và schema 17 cột `data/runs.csv`.
2. **[Báo cáo Kỹ thuật E1 (`E1_Bao_cao_Nop.pdf`)](docs/E1_Bao_cao_Nop.pdf)** *(bản nguồn [`E1_Bao_cao_Nop.md`](docs/E1_Bao_cao_Nop.md))*: Giải trình chi tiết mô hình toán học của trạng thái biên $B_k = (I, D, P, R)$, kiến trúc mô phỏng Python (`SubmissionStore`, `SQLiteLedger`) và phân tích từng bước trên 4 kịch bản mẫu.
3. **[Tổng hợp Kết quả E1 (`E1_Results_Summary.md`)](docs/E1_Results_Summary.md)**: Số liệu `tables/e1*.csv`, kiểm chứng stress 120 vòng (`tables/e1_stress_120.csv`), 4 phản ví dụ tối thiểu và đoạn nháp *Approach & Results (RQ1)*.
4. **[Tổng hợp Kết quả E2 (`E2_Results_Summary.md`)](docs/E2_Results_Summary.md)** & **[Giải thích Chi tiết E2 (`E2_Giai_Thich_Chi_Tiet.md`)](docs/E2_Giai_Thich_Chi_Tiet.md)**: Kết quả 34 mutant hợp lệ (`MR` vs `B1`, `B2`, `B4`, `B5`), chi phí 6 chỉ tiêu, ablation `MR2–MR5` và kiểm định Exact McNemar/Wilcoxon/A12/Holm.
5. **[Tổng hợp Kết quả E3 (`E3_Results_Summary.md`)](docs/E3_Results_Summary.md)** & **[Giải thích Chi tiết E3 (`E3_Giai_Thich_Chi_Tiet.md`)](docs/E3_Giai_Thich_Chi_Tiet.md)**: So sánh chiến lược `S1` (phân lớp) vs `S2` (ngẫu nhiên) và đối chứng ghép cặp 1-1 `S1` vs `S2_ctrl` trên 5 & 30 seeds.
6. **[Tổng hợp Kết quả E4 (`E4_Results_Summary.md`)](docs/E4_Results_Summary.md)** & **[Giải thích Chi tiết E4 (`E4_Giai_Thich_Chi_Tiet.md`)](docs/E4_Giai_Thich_Chi_Tiet.md)**: Ma trận 24 ô chuẩn hóa `N0–N3 × Z0–Z2`, 24 ô leave-one-out ablation (48 ô ablation tổng cộng) và kiểm tra an toàn `102` tổ hợp (`34 × 3`).
7. **[Kiểm toán bổ sung (`Audit_New_Findings_2026-12-22.md`)](docs/Audit_New_Findings_2026-12-22.md)**: Danh sách phát hiện P1/P2 vòng 2 và kết quả khắc phục.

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
| **19–21/12** | Chạy chính thức thực nghiệm **E2** (`MR` vs `B1, B2, B4`), **E3** (`S1` vs `S2` + audit 30 seeds) và **E4** (ma trận 24 ô chuẩn hóa × nhiễu, ablation & safety check); xuất bảng `tables/` và biểu đồ `figs/`. | `exp/e2.py`–`e4.py`, `exp/plots.py`, `data/runs.csv`, [E2](docs/E2_Results_Summary.md), [E3](docs/E3_Results_Summary.md), [E4](docs/E4_Results_Summary.md) | Hoàn thành |
| **22–25/12** | Tổng hợp bản thảo bài báo CCIS 8 trang (`paper/paper.tex`, `references.bib`), đối chiếu số liệu CSV và biên dịch sạch `paper/paper.pdf`. | [paper/paper.pdf](paper/paper.pdf), `make paper` | Hoàn thành |
---

## 2. Cấu trúc Thư mục

* `docs/` — Đặc tả kỹ thuật Mục 1 (`SPEC_Section1.pdf`), báo cáo kỹ thuật E1, tổng hợp & giải thích chi tiết E1–E4, báo cáo kiểm toán (`Audit_New_Findings_2026-12-22.md`), và các báo cáo tham khảo `Bottom-up/` & `Top-down/`.
* `configs/` — Cấu hình tham số khởi tạo (`default.yaml`) và cấu hình đóng băng chính thức (`freeze.yaml`).
* `sut/` — Đồng hồ giả (`clock.py`), giao diện cơ sở (`base.py`), mô hình tham chiếu (`reference.py`), `inspection.py` (snapshot bền vững & bất biến order–ledger/tham chiếu ID trước `N3`), `WorkflowA` + `SubmissionStore` (`workflow_a.py`), `SQLiteLedger` (`sqlite_ledger.py`), `WorkflowB` (`workflow_b.py`).
* `gen/` — Bộ sinh đầu vào tất định (`inputs.py`), bộ liệt kê điểm cắt hợp lệ (`cuts.py`) và lịch gián đoạn `S1` phân lớp / `S2` ngẫu nhiên (`schedules.py`).
* `mr/` — Bộ chuẩn hóa môi trường `N0–N3` & profile ablation (`normalize.py`), tiêm nhiễu tất định `Z0–Z2` (`noise.py`) và bộ kiểm tra `MR1–MR5` + lũy đẳng (`relations.py`).
* `exp/` — Schema 17 cột & kiểm tra `freeze_hash` (`schema.py`), hàm thống kê (`stats.py`), vẽ biểu đồ (`plots.py`), pilot (`pilot.py`), `e1_stress.py`, `e3_stress.py` và các kịch bản chính `e1.py`–`e4.py`.
* `mut/` — 30 mutant sinh tự động (`M01–M21`, `operators.py`), 6 mutant lấy cảm hứng từ mẫu lỗi (*pattern-inspired mutants*, `P01–P06`, `patterns.py`), registry (`registry.py`), bộ lọc tương đương 50 đầu vào (`filter.py`) và oracle đặc tả độc lập (`independent_oracle.py`).
* `base/` — Các baseline đối chứng `B1`, `B2` (DLD-style), `B4`, `B5` (Interrupted E2E + Reference Oracle) và bộ đánh giá chi phí 6 chỉ tiêu (`baselines.py`).
* `data/` — File `runs.csv` đầy đủ kết quả thực nghiệm `E1–E4` (17 cột).
* `tables/`, `figs/` — Các bảng thống kê CSV (bao gồm `mutants_independent_audit.csv`, `e2_cost_comparison.csv`, `e3_controlled_*.csv`, `e3_cost_comparison.csv`, `e4_masking_summary.csv`) và biểu đồ `.pdf` / `.png` của E1–E4.
* `paper/` — Mã nguồn LaTeX (`paper.tex`, `supplementary.tex`, `references.bib`, `llncs.cls`, `splncs04.bst`), bản PDF chính 8 trang (`paper.pdf`) và tài liệu bổ sung (`supplementary.pdf`).
* `tests/` — Kiểm thử đơn vị, hồi quy, kiểm chứng bản sửa đổi và đối chiếu số liệu bài báo (`pytest`).

---

## 3. Hướng dẫn Cài đặt & Kiểm chứng

```bash
make setup          # Tạo .venv và cài đủ thư viện từ requirements.txt
make check          # Kiểm tra header 17 cột data/runs.csv, freeze_hash configs/freeze.yaml và py_compile
make test           # Chạy toàn bộ bộ kiểm thử tự động pytest
make mr1            # Kiểm chứng bản đúng Workflow A và B qua MR1 trên mọi điểm cắt hợp lệ
make pilot          # Chạy pilot 5 mutant với configs/freeze.yaml -> tables/pilot_5_mutants.csv
make audit-mutants  # Kiểm chứng độc lập 36 mutant bằng oracle đặc tả -> tables/mutants_independent_audit.csv
make e1             # Chạy kịch bản E1 (Sufficiency của B_k)
make stress-e1      # Chạy vòng lặp kiểm thử xoay vòng 120 vòng cho E1 (python -X dev)
make e2             # Chạy kịch bản E2 (MR vs B1, B2, B4, B5 + chi phí 6 chỉ tiêu + Exact McNemar)
make e3             # Chạy kịch bản E3 (S1 vs S2 và đối chứng có kiểm soát S1 vs S2_ctrl trên 5 & 30 seeds)
make stress-e3      # Chạy kiểm chứng xếp hạng đa hạt giống 30 seeds cho MR, B3_ctrl, B3, B5, B4, B2, B1
make e4             # Chạy kịch bản E4 (24 ô + 48 ablation + 102 tổ hợp masking + Exact McNemar ghép cặp)
make all            # Chạy tuần tự toàn bộ E1 -> E4 với configs/freeze.yaml
make paper          # Biên dịch LaTeX + BibTeX cho paper/paper.tex và kiểm tra đúng 8 trang CCIS
make supplementary  # Biên dịch paper/supplementary.tex -> paper/supplementary.pdf
make package        # Đồng bộ PDF rời và đóng gói ZIP sạch (loại trừ .venv/.git/__pycache__/docs nội bộ)
```
