# Chương 05: Kiểm Định Thống Kê Phi Tham Số & Vẽ Biểu Đồ Xuất Bản E2 (`exp/stats.py`, `exp/plots.py`)

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E2 dùng ground truth từ oracle đặc tả cài riêng cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.

---

## Sơ đồ Luồng Xử Lý Thống Kê & Đồ Thị Trong E2

```mermaid
flowchart LR
    Matrix["Kết quả 34 Mutant x 4 Cấu hình (MR, B1, B2, B4)"]
    Vec1["Vector kill_rate: 0.0 hoặc 1.0 (n = 34)"]
    Vec2["Vector runs_to_kill_censored: -RTK hoặc -301.0 (n = 34)"]
    Wilcox["wilcoxon_paired(mr_vec, base_vec): Thống kê W & p_raw"]
    A12["vargha_delaney_a12(mr_vec, base_vec): Độ lớn hiệu ứng A12"]
    Holm["holm_step_down([p_B1, p_B2, p_B4]): Hiệu chỉnh đa kiểm định p_holm"]
    CSVStats["tables/e2_stats.csv (6 dòng kiểm định)"]
    ByClass["tables/e2_by_class.csv (8 lớp lỗi)"]
    PlotE2["plot_e2_kill_by_class: Matplotlib Agg + Hatch + CreationDate=None"]
    Figs["figs/e2_kill_by_class.pdf & .png"]

    Matrix --> Vec1
    Matrix --> Vec2
    Vec1 --> Wilcox
    Vec1 --> A12
    Vec2 --> Wilcox
    Vec2 --> A12
    Wilcox --> Holm --> CSVStats
    A12 --> CSVStats
    Matrix --> ByClass --> PlotE2 --> Figs
```

---

## Phần A: Giải Phẫu Toàn Bộ [`exp/stats.py`](../../../exp/stats.py) 

### Tổng quan cấu trúc 243 dòng của `exp/stats.py`

| source | component | purpose |
| --- | --- | --- |
| [L1–L12](../../../exp/stats.py#L1-L12) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L13–L29](../../../exp/stats.py#L13-L29) | `vargha_delaney_a12` | Compute exact Vargha-Delaney A12 effect size: P(X > Y) + 0.5 * P(X == Y). |
| [L32–L50](../../../exp/stats.py#L32-L50) | `wilcoxon_paired` | Run paired Wilcoxon signed-rank test on (x, y), handling all-zero differences safely. |
| [L53–L69](../../../exp/stats.py#L53-L69) | `holm_step_down` | Apply Holm-Bonferroni step-down multiplicity correction, preserving original order. |
| [L72–L89](../../../exp/stats.py#L72-L89) | `wilson_ci` | Compute exact Wilson score confidence interval clamped to [0.0, 1.0]. |
| [L92–L124](../../../exp/stats.py#L92-L124) | `two_proportion_z_test` | Compute pooled two-proportion z-test returning (z_stat, p_value). |
| [L127–L142](../../../exp/stats.py#L127-L142) | `_validate_binary_pair` | Thực hiện chức năng được mô tả trong phần giải phẫu bên dưới. |
| [L145–L159](../../../exp/stats.py#L145-L159) | `exact_mcnemar_test` | Kiểm định nhị phân ghép cặp chính xác. |
| [L162–L208](../../../exp/stats.py#L162-L208) | `paired_proportion_diff_ci` | Chênh lệch tỷ lệ ghép cặp và CI Newcombe. |
| [L211–L243](../../../exp/stats.py#L211-L243) | `paired_diff_bootstrap_ci` | CI bootstrap ghép cặp với seed tường minh. |


---

### Khối A.1 : Imports & Độ Lớn Hiệu Ứng Vargha–Delaney $\hat{A}_{12}$ (`vargha_delaney_a12`)

#### 1. Trích đoạn code gốc ([`stats.py:L1–L30`](../../../exp/stats.py#L1-L30))


```python
"""Deterministic statistical tests and effect-size helpers for P0 experiments (E2-E4)."""

from __future__ import annotations

import math
import random
import statistics
from typing import Sequence

from scipy import stats


def vargha_delaney_a12(x: Sequence[float], y: Sequence[float]) -> float:
    """Compute exact Vargha-Delaney A12 effect size: P(X > Y) + 0.5 * P(X == Y)."""
    n_x = len(x)
    n_y = len(y)
    if n_x == 0 or n_y == 0:
        raise ValueError("vargha_delaney_a12 requires non-empty sequences x and y")

    wins = 0.0
    for xi in x:
        xf = float(xi)
        for yj in y:
            yf = float(yj)
            if xf > yf:
                wins += 1.0
            elif xf == yf:
                wins += 0.5
    return wins / (n_x * n_y)

```
#### 2. Giải phẫu Cú pháp Python

* **`x: Sequence[float], y: Sequence[float]` :** Nhận vào bất kỳ dãy số nào (`list[int]`, `list[float]`, `tuple[float, ...]`). Bên trong vòng lặp, `xf = float(xi)` và `yf = float(yj)` ép kiểu tường minh sang số thực dấu phẩy động IEEE-754 để phép so sánh `>` và `==` hoạt động nhất quán kể cả khi truyền `int` hay `bool`.
* **Kiểm tra rỗng :** Nếu một trong hai dãy rỗng (`n_x == 0` hoặc `n_y == 0`), ném `ValueError` với thông báo rõ ràng thay vì để phép chia `wins / (n_x * n_y)` ở `` nổ lỗi `ZeroDivisionError` khó hiểu.
* **Vòng lặp đôi $O(n_x \cdot n_y)$ :** Duyệt vét cạn mọi cặp $(x_i, y_j) \in X \times Y$:
  * Nếu $x_i > y_j$: cộng `+1.0` điểm thắng (`wins += 1.0`).
  * Nếu $x_i = y_j$: cộng `+0.5` điểm hòa (`wins += 0.5`).
  * Nếu $x_i < y_j$: không cộng điểm (`+0.0`).

#### 3. Ý nghĩa Toán học & Kiểm chứng bằng tay trên số liệu thật của E2

Chỉ số $p$-value chỉ trả lời *"sự khác biệt có phải do may rủi không?"*, còn **Vargha–Delaney $\hat{A}_{12}$** trả lời *"phương pháp $X$ vượt trội phương pháp $Y$ lớn tới mức nào?"*:

$$
\hat{A}_{12}(X, Y) = \frac{\#\{(i, j) : x_i > y_j\} + 0.5 \cdot \#\{(i, j) : x_i = y_j\}}{n_x \cdot n_y} \in [0, 1]
$$

* **Ý nghĩa trực giác:** $\hat{A}_{12} = 0.50$ nghĩa là hai phương pháp ngang ngửa nhau; $\hat{A}_{12} \ge 0.56$ là hiệu ứng nhỏ; $\hat{A}_{12} \ge 0.64$ là hiệu ứng trung bình (ngưỡng mục tiêu `a12_threshold: 0.64` trong `configs/freeze.yaml`); $\hat{A}_{12} \ge 0.71$ là **hiệu ứng lớn (large effect size)**.
* **Tại sao dùng vòng lặp đôi $O(n_x n_y)$ thay vì công thức xấp xỉ qua tổng hạng Mann–Whitney $U$?** Với $n_x = n_y = 34$, $n_x \cdot n_y = 1.156$ phép so sánh chỉ mất chưa đầy `0.05` mili-giây trên Python, đổi lại kết quả **chính xác tuyệt đối**, hoàn toàn miễn nhiễm với sai số làm tròn hạng trung bình khi có nhiều giá trị hòa nhau (`ties` — rất phổ biến ở dữ liệu `0/1`)!
* **Kiểm chứng bằng tay 2 con số thật trong `tables/e2_stats.csv`:**
  1. **`MR` vs `B2` trên `kill_rate`:** Vector `MR` gồm `34` số `1.0`; vector `B2` gồm `15` số `1.0` và `19` số `0.0`.
     * Mỗi phần tử `1.0` của `MR` thắng toàn bộ `19` số `0.0` của `B2` ($34 \times 19 = 646$ trận thắng) và hòa với `15` số `1.0` của `B2` ($34 \times 15 \times 0.5 = 255$ điểm hòa):

$$
\hat{A}_{12}(\text{MR}, \text{B2}) = \frac{646 + 255}{34 \times 34} = \frac{901}{1156} = \frac{26.5}{34} \approx \mathbf{0.7794}
$$

  2. **`MR` vs `B4` trên `kill_rate`:** Vector `B4` gồm `18` số `1.0` và `16` số `0.0`:

$$
\hat{A}_{12}(\text{MR}, \text{B4}) = \frac{34 \times 16 + 0.5 \times (34 \times 18)}{34 \times 34} = \frac{16 + 9}{34} = \frac{25}{34} \approx \mathbf{0.7353}
$$

  3. **Giải mã hiện tượng tinh tế ở `MR` vs `B4` trên `runs_to_kill_penalized` ($\hat{A}_{12} = 0.6107$ trong khi Wilcoxon $W = 0.0$):**
     Trong `exp/e2.py:`, tốc độ diệt được đổi dấu thành **điểm hiệu quả âm** (`-RTK` nếu diệt được, `-301.0` nếu lọt; số càng gần `0` càng nhanh, ví dụ `-1 > -12 > -301`).
     * Trên **18 mutant dễ** do `MR1` diệt được: vì lịch `S1` xếp `MR1` chạy đầu tiên (xem Chương 04), cả `MR` và `B4` đều diệt đúng 18 mutant này ở **cùng số lượt chạy** (`1, 2` hoặc `3` lượt)!
     * Trên **16 mutant khó** (cần `MR2, MR3, MR4, MR5`): `MR` diệt gọn trong `4..17` lượt (`-17..-4`), còn `B4` bó tay chịu phạt `-301.0`.
     * Khi ghép **theo từng cặp cùng mutant** (Wilcoxon cặp ở Khối A.2), 18 mutant đầu có hiệu $x_i - y_i = 0$ (hòa), còn 16 mutant sau đều có $x_i > y_i$ (`MR` thắng tuyệt đối 16–0 $\Rightarrow W = 0.0$). Nhưng vì $\hat{A}_{12}(X, Y)$ so sánh **mọi cặp chéo $(x_i, y_j)$ giữa các mutant khác nhau** ($34 \times 34 = 1.156$ cặp), nên 16 điểm `-17..-4` của `MR` ở nhóm mutant khó khi ghép chéo với 18 điểm `-3..-1` của `B4` ở nhóm mutant dễ lại bị tính là nhỏ hơn (`-12 < -1`), kéo $\hat{A}_{12}$ biên xuống `0.6107`! Hiểu rõ bản chất bắt cặp vs. ghép chéo này giúp ta diễn giải số liệu trung thực và sắc bén tuyệt đối trong bài báo.

---

### Khối A.2 : Kiểm Định Dấu & Hạng Cặp Wilcoxon (`wilcoxon_paired`)

#### 1. Trích đoạn code gốc ([`stats.py:L32–L51`](../../../exp/stats.py#L32-L51))


```python
def wilcoxon_paired(
    x: Sequence[float],
    y: Sequence[float],
    alternative: str = "two-sided",
) -> tuple[float, float]:
    """Run paired Wilcoxon signed-rank test on (x, y), handling all-zero differences safely."""
    if len(x) != len(y):
        raise ValueError(f"wilcoxon_paired requires equal lengths, got {len(x)} vs {len(y)}")
    if len(x) == 0:
        raise ValueError("wilcoxon_paired requires at least one pair")
    if alternative not in ("two-sided", "greater", "less"):
        raise ValueError(f"Unsupported alternative: {alternative!r}")

    diffs = [float(xi) - float(yi) for xi, yi in zip(x, y)]
    if all(d == 0.0 for d in diffs):
        return (0.0, 1.0)

    res = stats.wilcoxon(diffs, zero_method="wilcox", alternative=alternative, method="auto")
    return (float(res.statistic), float(res.pvalue))

```
#### 2. Giải phẫu Cú pháp Python

* **Ba chốt chặn đầu vào :** Kiểm tra `len(x) == len(y)` (vì kiểm định cặp bắt buộc từng phần tử $x_i$ và $y_i$ phải đo trên **cùng một mutant thứ $i$**), kiểm tra không rỗng, và kiểm tra `alternative` chỉ thuộc 1 trong 3 chuỗi hợp lệ `("two-sided", "greater", "less")`.
* **`diffs = [float(xi) - float(yi) for xi, yi in zip(x, y)]` :** Hàm `zip(x, y)` ghép đôi từng phần tử tương ứng $(x_0, y_0), (x_1, y_1), \dots, (x_{n-1}, y_{n-1})$ để tính vector hiệu số $d_i = x_i - y_i$.
* **Chốt chặn sống còn `if all(d == 0.0 for d in diffs): return (0.0, 1.0)` :**
  * Tại sao phải có 2 dòng này? Vì trong thư viện `scipy.stats.wilcoxon(..., zero_method="wilcox")`, nếu hai phương pháp cho kết quả **giống hệt nhau trên mọi phần tử** (toàn bộ $d_i = 0.0$), hàm của SciPy sẽ loại bỏ hết các số `0` rồi ném ngoại lệ `ValueError: zero_method 'wilcox' and 'pratt' do not work if x - y is zero for all elements` làm sập toàn bộ pipeline!
  * Về mặt toán học, khi $x \equiv y$ không có bất kỳ khác biệt nào, thống kê kiểm định bằng `0.0` và xác suất ủng hộ giả thuyết không $H_0$ là tối đa `p_value = 1.0`. Hai dòng `` xử lý điểm kỳ dị này một cách hoàn hảo.

#### 3. Ý nghĩa Kỹ thuật của 3 Tham Số `scipy.stats.wilcoxon` 

1. `zero_method="wilcox"`: Quy tắc chuẩn của Frank Wilcoxon (1945) — loại bỏ các cặp hòa ($d_i = 0$) trước khi xếp hạng trị tuyệt đối $|d_i|$ từ nhỏ đến lớn.
2. `alternative="two-sided"`: Trong E2 (`exp/e2.py:`), tác giả chọn kiểm định **hai phía (`two-sided`)** thay vì một phía (`greater`). Kiểm định hai phía khắt khe hơn (nhân đôi diện tích đuôi phân phối) để phòng ngừa thiên kiến xác nhận (*confirmation bias*).
3. `method="auto"`: SciPy tự chọn phân phối chính xác (*exact permutation distribution*) khi cỡ mẫu nhỏ không có đồng hạng, hoặc xấp xỉ chuẩn có hiệu chỉnh đồng hạng (*tie-corrected normal approximation*) khi có nhiều cặp đồng hạng như dữ liệu nhị phân `0/1`.
   * *Ví dụ giải thích `wilcoxon_stat = 1.0` ở dòng `MR vs B2, runs_to_kill_penalized`:* Giữa `MR` và `B2`, có 12 mutant hòa nhau (`d_i = 0`), 21 mutant `MR` thắng lớn (`MR` diệt trong `1..17` lượt còn `B2` lọt `-301` hoặc chậm hơn), và **duy nhất 1 mutant (`M13_B`) mà `B2` diệt ở lượt `2` nhanh hơn `MR` diệt ở lượt `10`** ($d_{\text{M13\_B}} = -10 - (-2) = -8 < 0$). Trong 22 cặp khác `0`, trị tuyệt đối $|-8| = 8$ là khoảng cách **nhỏ nhất** (xếp hạng `rank = 1`, vì các cặp kia đều lệch hàng trăm lượt `~284..300`), nên tổng hạng âm $W^- = 1.0$ và thống kê hai phía $W = \min(W^+, W^-) = \mathbf{1.0}$!

---

### Khối A.3 : Hiệu Chỉnh Đa Kiểm Định Holm–Bonferroni (`holm_step_down`)

#### 1. Trích đoạn code gốc ([`stats.py:L53–L70`](../../../exp/stats.py#L53-L70))


```python
def holm_step_down(p_values: Sequence[float]) -> list[float]:
    """Apply Holm-Bonferroni step-down multiplicity correction, preserving original order."""
    m = len(p_values)
    if m == 0:
        return []
    for p in p_values:
        if not (0.0 <= float(p) <= 1.0) or math.isnan(float(p)):
            raise ValueError(f"Invalid p-value for Holm correction: {p!r}")

    indexed = sorted(enumerate(float(p) for p in p_values), key=lambda item: item[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p_val) in enumerate(indexed):
        scaled = (m - rank) * p_val
        running_max = min(1.0, max(running_max, scaled))
        adjusted[orig_idx] = running_max
    return adjusted

```
#### 2. Giải phẫu Cú pháp Python

* **Bẫy IEEE-754 với `NaN` :** Tại sao viết `not (0.0 <= float(p) <= 1.0)` rồi mà vẫn viết thêm `or math.isnan(float(p))`? Thực ra trong chuẩn dấu phẩy động IEEE-754, mọi phép so sánh `0.0 <= float('nan') <= 1.0` đều trả về `False`, nên `not (...)` đã bắt được `NaN`; việc viết thêm `or math.isnan(...)` giúp ý đồ bảo vệ chống giá trị `NaN` hiển hiện rõ ràng ngay trên mặt chữ cho người đọc code.
* **Kỹ thuật "Đánh số $\to$ Sắp xếp $\to$ Trả về đúng chỗ cũ" :**
  1. `enumerate(...)` gắn chỉ số gốc `orig_idx` cho từng $p$-value: `[(0, p_0), (1, p_1), ..., (m-1, p_{m-1})]`.
  2. `sorted(..., key=lambda item: item[1])` sắp xếp các cặp theo giá trị $p$ **tăng dần** $p_{(0)} \le p_{(1)} \le \dots \le p_{(m-1)}$ (Python `timsort` là thuật toán sắp xếp ổn định *stable sort*).
  3. Vòng lặp `for rank, (orig_idx, p_val) in enumerate(indexed):` giải nén kép (*nested tuple unpacking*): `rank` chạy `0, 1, ..., m - 1`, còn `orig_idx` nhớ vị trí ban đầu để gán `adjusted[orig_idx] = running_max` trả kết quả về **đúng thứ tự gốc** của danh sách truyền vào!

#### 3. Ý nghĩa Toán học & Tại sao bắt buộc phải có Kẹp Đơn Điệu Tích Lũy (`running_max`)?

Khi so sánh `MR` cùng lúc với $m = 3$ đối thủ (`B1`, `B2`, `B4`), nếu dùng ngưỡng $\alpha = 0.05$ thô cho từng cặp thì nguy cơ kết luận nhầm ít nhất 1 cặp (*Family-Wise Error Rate — FWER*) sẽ đội lên. Phương pháp bậc thang **Holm–Bonferroni (1979)** kiểm soát chặt FWER $\le \alpha$ mà mạnh hơn (ít bảo thủ hơn) phép nhân đồng loạt $m \cdot p$ của Bonferroni cổ điển:

$$
\tilde{p}_{(k)} = \min\!\left(1.0,\; \max_{0 \le j \le k} (m - j) \cdot p_{(j)}\right), \qquad k = 0, 1, \dots, m - 1
$$

* **Ví dụ 1 — Minh họa vai trò của `max(running_max, scaled)` (chính là ca test tại `tests/test_e2.py:`):**
  Giả sử `p_values = [0.04, 0.01, 0.03]` ($m = 3$):
  1. Sắp tăng dần kèm `orig_idx`: `(1, 0.01)`, `(2, 0.03)`, `(0, 0.04)`.
  2. `rank = 0` (`orig_idx = 1`, $p = 0.01$): `scaled = (3 - 0) * 0.01 = 0.03` $\to$ `running_max = 0.03` $\to$ `adjusted[1] = 0.03`.
  3. `rank = 1` (`orig_idx = 2`, $p = 0.03$): `scaled = (3 - 1) * 0.03 = 0.06` $\to$ `running_max = max(0.03, 0.06) = 0.06` $\to$ `adjusted[2] = 0.06`.
  4. `rank = 2` (`orig_idx = 0`, $p = 0.04$): `scaled = (3 - 2) * 0.04 = 0.04`! Nếu không kẹp `max(running_max, scaled)`, giả thuyết yếu hơn ($p = 0.04$) lại có $p_{\text{adj}} = 0.04 < 0.05$ (được bác bỏ $H_0$) trong khi giả thuyết mạnh hơn ($p = 0.03$) lại có $p_{\text{adj}} = 0.06 > 0.05$ (không bác bỏ được $H_0$ — phi lý!). Nhờ `running_max = max(0.06, 0.04) = 0.06`, hàm gán `adjusted[0] = 0.06`, trả về **`[0.06, 0.03, 0.06]`** hoàn toàn nhất quán!
* **Ví dụ 2 — Giải thích câu đố làm tròn `"Tại sao 3 × 1e-08 lại ra 2e-08?"` trong `tables/e2_stats.csv`:**
  Ở dòng `MR vs B1, kill_rate`, giá trị $p$ thô chính xác từ SciPy là $p_{\text{exact}} = 5.511207 \times 10^{-9}$.
  * Khi ghi cột `p_value`, `round(5.511207e-09, 8)` làm tròn chữ số thập phân thứ 8 (`0.0000000055...`) lên thành `0.00000001` = **`1e-08`**.
  * Trong khi đó, `holm_step_down` nhân số thực **chưa làm tròn** với $m - 0 = 3$: $3 \times 5.511207 \times 10^{-9} = 1.653362 \times 10^{-8}$, rồi sau đó mới gọi `round(..., 8)` ở `exp/e2.py:`, làm tròn `0.0000000165...` thành `0.00000002` = **`2e-08`**!

---

### Khối A.4 : Khoảng Tin Cậy Nhị Thức Wilson Score (`wilson_ci`)

#### 1. Trích đoạn code gốc ([`stats.py:L72–L90`](../../../exp/stats.py#L72-L90))


```python
def wilson_ci(successes: int, total: int, confidence: float = 0.95) -> tuple[float, float]:
    """Compute exact Wilson score confidence interval clamped to [0.0, 1.0]."""
    if total <= 0:
        raise ValueError(f"total must be > 0, got {total!r}")
    if successes < 0 or successes > total:
        raise ValueError(f"successes must be in [0, {total}], got {successes!r}")
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence!r}")

    p_hat = successes / total
    z = float(stats.norm.ppf(1.0 - (1.0 - confidence) / 2.0))
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p_hat + z2 / (2.0 * total)) / denom
    margin = (z / denom) * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * total)) / total)
    low = max(0.0, center - margin)
    high = min(1.0, center + margin)
    return (low, high)

```
#### 2. Giải phẫu Cú pháp Python & Toán học

* **`stats.norm.ppf(1.0 - (1.0 - confidence) / 2.0)` :** Hàm phân vị ngược chuẩn tắc $\Phi^{-1}(1 - \alpha/2)$ (*Percent Point Function*). Với `confidence = 0.95` ($\alpha = 0.05$), `1.0 - 0.025 = 0.975` $\Rightarrow z \approx 1.959964$.
* **Tại sao không dùng công thức Wald cổ điển $\hat{p} \pm z\sqrt{\hat{p}(1-\hat{p})/n}$?**
  Vì khi tỉ lệ quan sát chạm biên $\hat{p} = 0$ (ví dụ `0/200` báo động giả hoặc `0/34` mutant) hay $\hat{p} = 1$ (`34/34` mutant), công thức Wald suy biến vô nghĩa thành `[0.0, 0.0]` hoặc `[1.0, 1.0]` (ảo tưởng độ bất định bằng 0!). Ngược lại, **Wilson Score (1927)** giải nghiệm phương trình bậc hai của kiểm định tỉ lệ chuẩn tắc:

$$
\text{CI}_{\text{Wilson}} = \frac{\hat{p} + \dfrac{z^2}{2n} \pm z\sqrt{\dfrac{\hat{p}(1-\hat{p})}{n} + \dfrac{z^2}{4n^2}}}{1 + \dfrac{z^2}{n}}
$$

  Nhờ hạng tử $\frac{z^2}{4n^2} > 0$ dưới dấu căn, ngay cả khi `successes = 0, total = 200` (như ca kiểm thử trong `tests/test_e2.py:`), `wilson_ci(0, 200)` vẫn cho khoảng tin cậy hợp lý `[0.0000, 0.0188]`!
* **`max(0.0, ...)` và `min(1.0, ...)` :** Chống sai số dấu phẩy động cỡ `-1e-17` hoặc `1.0000000000000002` vượt ra ngoài đoạn xác suất `[0.0, 1.0]`.

---

### Khối A.5 : Kiểm Định $z$ Hai Tỉ Lệ Gộp (`two_proportion_z_test`)

#### 1. Trích đoạn code gốc ([`stats.py:L92–L243`](../../../exp/stats.py#L92-L243))


```python
def two_proportion_z_test(
    k1: int,
    n1: int,
    k2: int,
    n2: int,
    alternative: str = "two-sided",
) -> tuple[float, float]:
    """Compute pooled two-proportion z-test returning (z_stat, p_value)."""
    if n1 <= 0 or n2 <= 0:
        raise ValueError(f"Sample sizes must be > 0, got n1={n1}, n2={n2}")
    if k1 < 0 or k1 > n1 or k2 < 0 or k2 > n2:
        raise ValueError(f"Invalid counts k1={k1}/{n1}, k2={k2}/{n2}")
    if alternative not in ("two-sided", "greater", "less"):
        raise ValueError(f"Unsupported alternative: {alternative!r}")

    p1 = k1 / n1
    p2 = k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    if p_pool <= 0.0 or p_pool >= 1.0:
        return (0.0, 1.0)

    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2))
    if se == 0.0:
        return (0.0, 1.0)
    z = (p1 - p2) / se

    if alternative == "two-sided":
        p_val = float(2.0 * stats.norm.sf(abs(z)))
    elif alternative == "greater":
        p_val = float(stats.norm.sf(z))
    else:
        p_val = float(stats.norm.cdf(z))
    return (float(z), min(1.0, max(0.0, p_val)))


def _validate_binary_pair(
    x_bin: Sequence[int | float],
    y_bin: Sequence[int | float],
) -> tuple[list[int], list[int]]:
    if len(x_bin) != len(y_bin):
        raise ValueError(f"Paired binary inputs must have equal length, got {len(x_bin)} vs {len(y_bin)}")
    if len(x_bin) == 0:
        raise ValueError("Paired binary inputs must be non-empty")
    xs: list[int] = []
    ys: list[int] = []
    for xi, yi in zip(x_bin, y_bin):
        if xi not in (0, 1) or yi not in (0, 1):
            raise ValueError(f"Paired binary inputs must contain only 0/1 values, got ({xi!r}, {yi!r})")
        xs.append(int(xi))
        ys.append(int(yi))
    return xs, ys


def exact_mcnemar_test(
    x_bin: Sequence[int | float],
    y_bin: Sequence[int | float],
    alternative: str = "two-sided",
) -> tuple[int, int, float]:
    """Compute exact McNemar test on paired binary outcomes; returns (b, c, p_value)."""
    if alternative not in ("two-sided", "greater", "less"):
        raise ValueError(f"Unsupported alternative: {alternative!r}")
    xs, ys = _validate_binary_pair(x_bin, y_bin)
    b = sum(1 for xi, yi in zip(xs, ys) if xi == 1 and yi == 0)
    c = sum(1 for xi, yi in zip(xs, ys) if xi == 0 and yi == 1)
    if b + c == 0:
        return (0, 0, 1.0)
    res = stats.binomtest(b, n=b + c, p=0.5, alternative=alternative)
    return (b, c, min(1.0, max(0.0, float(res.pvalue))))


def paired_proportion_diff_ci(
    x_bin: Sequence[int | float],
    y_bin: Sequence[int | float],
    confidence: float = 0.95,
) -> tuple[float, float, float]:
    """Compute paired risk difference (p_x - p_y) and Newcombe score CI clamped to [-1, 1]."""
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence!r}")
    xs, ys = _validate_binary_pair(x_bin, y_bin)
    n = len(xs)
    a = sum(1 for xi, yi in zip(xs, ys) if xi == 1 and yi == 1)
    b = sum(1 for xi, yi in zip(xs, ys) if xi == 1 and yi == 0)
    c = sum(1 for xi, yi in zip(xs, ys) if xi == 0 and yi == 1)
    d = sum(1 for xi, yi in zip(xs, ys) if xi == 0 and yi == 0)

    r1 = a + b
    r2 = c + d
    c1 = a + c
    c2 = b + d

    p1 = r1 / n
    p2 = c1 / n
    diff = p1 - p2

    l1, u1 = wilson_ci(r1, n, confidence=confidence)
    l2, u2 = wilson_ci(c1, n, confidence=confidence)

    denom_sq = float(r1 * r2 * c1 * c2)
    if denom_sq <= 0.0:
        phi = 0.0
    else:
        num = float(a * d - b * c)
        if num > 0.0:
            num = max(0.0, num - n / 2.0)
        phi = num / math.sqrt(denom_sq)

    dl = p1 - l1
    du = u1 - p1
    el = p2 - l2
    eu = u2 - p2

    delta = math.sqrt(max(0.0, dl * dl - 2.0 * phi * dl * eu + eu * eu))
    epsilon = math.sqrt(max(0.0, du * du - 2.0 * phi * du * el + el * el))

    ci_low = max(-1.0, diff - delta)
    ci_high = min(1.0, diff + epsilon)
    return (float(diff), float(ci_low), float(ci_high))


def paired_diff_bootstrap_ci(
    x: Sequence[float],
    y: Sequence[float],
    confidence: float = 0.95,
    n_boot: int = 5000,
    seed: int = 20261207,
) -> tuple[float, float, float]:
    """Compute paired mean difference (x - y) and deterministic percentile bootstrap CI."""
    if len(x) != len(y):
        raise ValueError(f"paired_diff_bootstrap_ci requires equal lengths, got {len(x)} vs {len(y)}")
    if len(x) == 0:
        raise ValueError("paired_diff_bootstrap_ci requires at least one pair")
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence!r}")
    if n_boot <= 0:
        raise ValueError(f"n_boot must be > 0, got {n_boot!r}")

    diffs = [float(xi) - float(yi) for xi, yi in zip(x, y)]
    mean_diff = float(statistics.mean(diffs))
    if all(d == diffs[0] for d in diffs):
        return (mean_diff, mean_diff, mean_diff)

    n = len(diffs)
    rng = random.Random(seed)
    boot_means = [
        statistics.fmean(diffs[rng.randrange(n)] for _ in range(n))
        for _ in range(n_boot)
    ]
    boot_means.sort()
    alpha = (1.0 - confidence) / 2.0
    lo_idx = max(0, min(n_boot - 1, int(math.floor(alpha * (n_boot - 1)))))
    hi_idx = max(0, min(n_boot - 1, int(math.ceil((1.0 - alpha) * (n_boot - 1)))))
    return (mean_diff, float(boot_means[lo_idx]), float(boot_means[hi_idx]))
```

Exact McNemar dùng kết quả nhị phân ghép cặp trên cùng mutant hoặc cùng lịch kiểm thử. Hai ô bất đồng là `b` (x phát hiện, y không) và `c` (ngược lại). Hàm dùng kiểm định nhị thức chính xác với p=0,5 trên b+c. Khi không có cặp bất đồng, p=1. E2 dùng phép kiểm này cho kill rate.

Khoảng tin cậy Newcombe cho chênh lệch tỷ lệ ghép cặp giữ cấu trúc bảng bốn ô của các cặp quan sát. Báo cáo chênh lệch và khoảng tin cậy cùng p-value, thay vì suy ý nghĩa thực tế chỉ từ ngưỡng 0,05.

Bootstrap lấy lại mẫu trên các cặp sai khác với RNG có seed, mặc định 5.000 mẫu. E3 tính khoảng tin cậy cho chênh lệch AUC/RTK hoặc tỷ lệ trung bình theo mutant khi các giá trị không còn nhị phân.

## Phần B: Giải Phẫu [`exp/plots.py`](../../../exp/plots.py) (``, Kèm Tổng Quan ``)

### Tổng quan cấu trúc 403 dòng của `exp/plots.py`

| source | component | purpose |
| --- | --- | --- |
| [L1–L25](../../../exp/plots.py#L1-L25) | Imports và dữ liệu cấp mô-đun | Schema và cấu hình dùng bởi các hàm bên dưới. |
| [L26–L112](../../../exp/plots.py#L26-L112) | `plot_e2_kill_by_class` | Render grouped bar chart of kill rates by fault class for MR, B1, B2, and B4. |
| [L115–L199](../../../exp/plots.py#L115-L199) | `plot_e3_kill_curve` | Render S1 vs. S2 (B3) kill-rate curves across budget checkpoints with 5-seed min-max bands. |
| [L202–L297](../../../exp/plots.py#L202-L297) | `plot_e4_false_alarms` | Render 1x2 false-alarm grid with 95% Wilson CIs for MR and B2 across N0-N3 and Z0-Z2. |
| [L300–L403](../../../exp/plots.py#L300-L403) | `plot_e4_component_ablation` | Render 1x2 leave-one-out normalization ablation chart across Z0-Z2 with 95% Wilson CIs. |


---

### Khối B.1 : Chế Độ Headless `matplotlib.use("Agg")` & Bảng Nhãn `_CLASS_LABELS`

#### 1. Trích đoạn code gốc ([`plots.py:L1–L19`](../../../exp/plots.py#L1-L19))


```python
"""Headless Matplotlib plotting helpers for P0 experiments (PDF + PNG export)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_CLASS_LABELS: dict[str, str] = {
    "data_loss": "Data Loss",
    "identity": "Identity",
    "step_offset": "Step Offset",
    "multiplicity": "Multiplicity",
    "dependency_connectivity": "Dep./Conn.",
```
#### 2. Giải phẫu Cú pháp Python & Quy Tắc Sống Còn Của Matplotlib

* **Tại sao `matplotlib.use("Agg")`  BẮT BUỘC phải đặt TRƯỚC `import matplotlib.pyplot as plt` ?**
  * Ngay khoảnh khắc Python thực thi `import matplotlib.pyplot as plt`, Matplotlib sẽ tự động dò tìm hệ thống cửa sổ đồ họa của hệ điều hành (`Cocoa`/`MacOSX` trên macOS, `TkAgg`/`QtAgg` trên Linux/Windows). Nếu chạy trong máy chủ CI/CD, container Docker hoặc tiến trình kiểm thử ngầm không có màn hình hiển thị (`$DISPLAY` trống), việc khởi tạo GUI backend có thể gây treo hoặc văng lỗi crash!
  * Gọi `matplotlib.use("Agg")` (*Anti-Grain Geometry* — bộ kết xuất đồ họa thuần bộ nhớ C++) **trước** khi nạp `pyplot` khóa cứng chế độ vẽ ngầm (*headless*), không bao giờ bật cửa sổ popup và cho nét chữ/đường kẻ đồng nhất trên mọi môi trường.
* **`_CLASS_LABELS` :** Rút gọn các tên kỹ thuật dài như `"dependency_connectivity"` thành `"Dep./Conn."` hay `"schema_expiry_atomicity"` thành `"Schema/Atom."` để 8 nhóm cột nằm vừa vặn trên một hàng ngang trang giấy hội nghị Springer CCIS mà không bị đè chữ lên nhau.

---

### Khối B.2 : Dựng Cột Ghép Lệch Tâm `-1.5w..+1.5w`, Vân `hatch` Đen Trắng & Nhãn Phần Trăm

#### 1. Trích đoạn code gốc ([`plots.py:L22–L92`](../../../exp/plots.py#L22-L92))


```python
    "pattern_based": "Pattern-Insp.",
}


def plot_e2_kill_by_class(
    by_class_rows: list[dict[str, Any]],
    out_pdf: Path,
    out_png: Path | None = None,
) -> tuple[Path, Path]:
    """Render grouped bar chart of kill rates by fault class for MR, B1, B2, and B4."""
    if out_png is None:
        out_png = out_pdf.with_suffix(".png")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    labels = [
        f"{_CLASS_LABELS.get(str(r['fault_class']), str(r['fault_class']))}\n(n={int(r['n_mutants'])})"
        for r in by_class_rows
    ]
    mr_rates = [float(r["mr_kill_rate"]) for r in by_class_rows]
    b1_rates = [float(r["b1_kill_rate"]) for r in by_class_rows]
    b2_rates = [float(r["b2_kill_rate"]) for r in by_class_rows]
    b4_rates = [float(r["b4_kill_rate"]) for r in by_class_rows]
    has_b5 = all("b5_kill_rate" in r for r in by_class_rows)
    b5_rates = [float(r["b5_kill_rate"]) for r in by_class_rows] if has_b5 else []

    x = np.arange(len(labels), dtype=float)

    fig, ax = plt.subplots(figsize=(10.8, 4.5))
    if has_b5:
        width = 0.16
        series = [
            ("MR (MR1-MR5)", mr_rates, -2.0 * width, "#1f77b4", None),
            ("B1 (E2E)", b1_rates, -1.0 * width, "#7f7f7f", "//"),
            ("B2 (DLD-Style)", b2_rates, 0.0 * width, "#ff7f0e", ".."),
            ("B4 (MR1 Only)", b4_rates, 1.0 * width, "#2ca02c", "\\\\"),
            ("B5 (Int. E2E+Ref)", b5_rates, 2.0 * width, "#9467bd", "xx"),
        ]
        title_str = "E2 (RQ2): Fault Detection by Fault Class (MR Suite vs. B1, B2, B4, B5)"
        n_cols = 5
    else:
        width = 0.19
        series = [
            ("MR (MR1-MR5)", mr_rates, -1.5 * width, "#1f77b4", None),
            ("B1 (End-to-End)", b1_rates, -0.5 * width, "#7f7f7f", "//"),
            ("B2 (DLD-Style)", b2_rates, 0.5 * width, "#ff7f0e", ".."),
            ("B4 (MR1 Only)", b4_rates, 1.5 * width, "#2ca02c", "\\\\"),
        ]
        title_str = "E2 (RQ2): Fault Detection by Fault Class (MR Suite vs. B1, B2, B4)"
        n_cols = 4

    for label, vals, offset, color, hatch in series:
        bars = ax.bar(
            x + offset,
            vals,
            width,
            label=label,
            color=color,
            edgecolor="#222222",
            linewidth=0.6,
            hatch=hatch,
        )
        for bar in bars:
            h = bar.get_height()
            if h > 0.0:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h + 0.015,
                    f"{h:.0%}",
                    ha="center",
                    va="bottom",
```
#### 2. Giải phẫu Cú pháp Python, NumPy & Toán Học Căn Tâm Cột Ghép

* **`out_pdf.with_suffix(".png")` :** Phương thức tiện lợi của `pathlib.Path` tự động thay đuôi `.pdf` thành `.png` nếu người gọi không truyền `out_png` riêng.
* **Nhãn 2 dòng kèm cỡ mẫu `\n(n=...)` :** Chèn ký tự xuống dòng `\n` ngay trong nhãn trục X để tạo nhãn như `"Identity\n(n=6)"` — người đọc nhìn biểu đồ biết ngay mẫu số thực tế của từng lớp lỗi mà không cần lật lại bảng số liệu!
* **Phép cộng vector hóa NumPy `x + offset` :**
  * `x = np.arange(len(labels), dtype=float)` tạo mảng NumPy 1 chiều `[0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]` (tâm của 8 nhóm lớp lỗi, cách đều nhau `1.0` đơn vị).
  * Khác với `list` thuần của Python (viết `[0, 1] + 0.1` sẽ báo `TypeError`), mảng NumPy hỗ trợ **broadcasting**: `x + offset` cộng số thực `offset` vào **từng phần tử** của `x` cùng lúc!
  * **Tại sao các hệ số dịch tâm lại là `-1.5, -0.5, +0.5, +1.5` nhân với `width = 0.19`?**
    Vì có $k = 4$ cột nằm cạnh nhau đối xứng quanh vạch chia nguyên `x[i]`:
    * Cột 1 (`MR`): tâm ở $x_i - 1.5w$ (mép trái $x_i - 2w$, mép phải $x_i - w$)
    * Cột 2 (`B1`): tâm ở $x_i - 0.5w$ (mép trái $x_i - w$, mép phải $x_i$)
    * Cột 3 (`B2`): tâm ở $x_i + 0.5w$ (mép trái $x_i$, mép phải $x_i + w$)
    * Cột 4 (`B4`): tâm ở $x_i + 1.5w$ (mép trái $x_i + w$, mép phải $x_i + 2w$)
    Tổng bề rộng cả cụm 4 cột là $4 \times 0.19 = 0.76 < 1.0$, chừa đúng khoảng trống `1.0 - 0.76 = 0.24` đơn vị thoáng mắt giữa hai nhóm lớp lỗi kế tiếp, và vạch dấu `ax.set_xticks(x)` nằm **chính giữa tuyệt đối** của cụm 4 cột!
* **Vân gạch `hatch` phục vụ in ấn đen trắng & người mù màu (``, ``):**
  * `MR`: màu xanh lam `#1f77b4`, đặc (`hatch=None`)
  * `B1`: màu xám `#7f7f7f`, gạch chéo sắc (`hatch="//"`)
  * `B2`: màu cam `#ff7f0e`, chấm bi (`hatch=".."`)
  * `B4`: màu lục `#2ca02c`, gạch chéo huyền (`hatch="\\\\"` — phải viết 4 dấu gạch ngược trong chuỗi Python để biểu diễn 2 ký tự `\\` mật độ dày của Matplotlib!).
  Nhờ kết hợp cả bảng màu phân biệt mù màu (*colorblind-safe Tableau-10*) lẫn vân `hatch` khác nhau, khi giám khảo in bài báo ra giấy trắng đen, 4 cột vẫn phân biệt rõ 100%!
* **Định dạng phần trăm `f"{h:.0%}"` & xoay chữ thông minh :**
  * Chỉ vẽ nhãn số khi chiều cao cột `h > 0.0` (tránh dải chữ `0%` rối mắt của `B1` sát trục hoành).
  * `f"{h:.0%}"` tự động nhân `h` với `100`, làm tròn `0` số lẻ và gắn ký hiệu `%` (ví dụ `0.6667` $\to$ `"67%"`, `1.0` $\to$ `"100%"`).
  * `rotation=90 if h > 0.1 else 0`: Với cột cao $> 10\%$, xoay dọc nhãn `90` độ đặt tại tâm ngang `bar.get_x + bar.get_width / 2.0` và nhích lên `+0.015` phía trên đỉnh cột để 3 nhãn `"100%"` đứng sát nhau (ở lớp `Data Loss` hay `Control Dep.`) không chạm vào nhau!

---

### Khối B.3 : Tinh Chỉnh Khung Đồ Thị & Xuất PDF Tất Định (`CreationDate: None`)

#### 1. Trích đoạn code gốc ([`plots.py:L93–L110`](../../../exp/plots.py#L93-L110))


```python
                    fontsize=6.2,
                    rotation=90 if h > 0.1 else 0,
                )

    ax.set_ylabel("Mutation Kill Rate", fontsize=10)
    ax.set_title(title_str, fontsize=11, pad=26)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.3)
    ax.set_ylim(0.0, 1.15)
    ax.yaxis.grid(True, linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=n_cols, fontsize=8.0, frameon=True)

    fig.tight_layout()
    fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})
    fig.savefig(out_png, format="png", dpi=300)
```
#### 2. Giải phẫu Cú pháp & 4 Kỹ Thuật Xuất Bản Đỉnh Cao

1. **`ax.set_ylim(0.0, 1.15)` :** Dù tỉ lệ diệt tối đa là `1.0` (`100%`), trục tung được nới trần lên `1.15` để chừa khoảng không phía trên đỉnh cột `1.0` cho dòng chữ dọc `"100%"` không bị đụng trần đồ thị!
2. **`ax.set_axisbelow(True)` & tắt viền `top`/`right` :** Đặt đường lưới đứt nét ngang nằm **phía sau** các cột màu (không cắt ngang thân cột) và ẩn hai đường khung thừa trên – phải theo nguyên lý tối giản mực in (*data-ink ratio*) của Edward Tufte. Chú thích `ax.legend(..., bbox_to_anchor=(0.5, 1.01), ncol=4)` trải ngang 4 mục thành 1 thanh gọn ngay dưới tiêu đề (`pad=26`).
3. **`metadata={"CreationDate": None}`  — Chìa khóa tái lập PDF không bẩn `git diff`:**
   * Theo mặc định, mỗi lần gọi `fig.savefig("...pdf")`, Matplotlib nhúng giờ hệ thống hiện tại vào trường `/CreationDate` bên trong file PDF. Hệ quả là dù dữ liệu không đổi một con số nào, chạy lại `make e2` vẫn làm `git status` báo file `figs/e2_kill_by_class.pdf` bị sửa đổi!
   * Truyền `metadata={"CreationDate": None}` xóa sạch dấu thời gian nhúng trong PDF, giúp file vector PDF xuất ra có tính **tất định nhị phân** khi chạy lại trên cùng môi trường.
4. **`plt.close(fig)` :** Giải phóng ngay lập tức đối tượng `Figure` khỏi bộ nhớ quản lý toàn cục của `pyplot`. Nếu quên dòng này khi chạy bộ unit test gọi `run_e2` lặp lại nhiều lần, Matplotlib sẽ tích tụ các `Figure` ngầm gây rò rỉ RAM và cảnh báo `RuntimeWarning: More than 20 figures have been opened`.

---

### Khối B.4 (`` — Tham Chiếu Sang E3 & E4): Ba Hàm Đồ Thị Chung Của Dự Án

Phần còn lại của `exp/plots.py` áp dụng nhất quán cùng khuôn mẫu kỹ thuật của `plot_e2_kill_by_class` (`Agg`, bảng màu + `hatch`, `set_axisbelow(True)`, `CreationDate=None`, `dpi=300`, `plt.close(fig)`) cho hai thực nghiệm tiếp theo:
* **`plot_e3_kill_curve` :** Vẽ đường cong hội tụ tốc độ diệt mutant qua các mốc ngân sách `[0, 10, 25, 50, 100, 300]` giữa `S1 Stratified` (nét liền xanh) và `S2 / B3 Random Cut` (nét đứt đỏ), dùng `ax.fill_between(xs, mins, maxs, alpha=0.16)` tô dải biên độ `min–max` qua 5 seed và chú thích diện tích dưới đường cong chuẩn hóa `AUC`.
* **`plot_e4_false_alarms`  & `plot_e4_component_ablation` :** Dựng khung đôi `plt.subplots(1, 2, sharey=True)` so sánh tỉ lệ báo động giả của `MR` và `B2` qua 4 cấp chuẩn hóa `N0–N3` (hoặc 5 cấu hình cắt bỏ `N3_no_*`) dưới 3 mức nhiễu `Z0, Z1, Z2`, vẽ thanh sai số bất đối xứng `yerr=[err_low, err_high]` tính trực tiếp từ hàm `wilson_ci` ở Phần A và kẻ đường ngang đứt nét `ax.axhline(dld_reference)` tại mốc tham chiếu `10.4%` của DLD.
