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
    "control_dependence": "Control Dep.",
    "schema_expiry_atomicity": "Schema/Atom.",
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
    plt.close(fig)
    return out_pdf, out_png


def plot_e3_kill_curve(
    summary_rows: list[dict[str, Any]],
    seed_curves: dict[str, list[list[float]]],
    checkpoints: Sequence[int],
    out_pdf: Path,
    out_png: Path | None = None,
) -> tuple[Path, Path]:
    """Render S1 vs. S2 (B3) kill-rate curves across budget checkpoints with 5-seed min-max bands."""
    if out_png is None:
        out_png = out_pdf.with_suffix(".png")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cp_list = [int(c) for c in checkpoints]
    xs = [0, *cp_list]
    x_pos = np.arange(len(xs), dtype=float)

    fig, ax = plt.subplots(figsize=(8.6, 4.5))
    styles: dict[str, tuple[str, str, str, str, dict[int, tuple[int, int]]]] = {
        "S1": ("S1 Stratified", "#1f77b4", "-", "o", {10: (-18, 12), 25: (0, 12)}),
        "S2_ctrl": ("S2_ctrl (Controlled Random)", "#2ca02c", "-.", "^", {}),
        "S2": ("S2 / B3 Random Cut", "#d62728", "--", "s", {10: (14, -18), 25: (10, -18)}),
    }

    for row in summary_rows:
        strat = str(row["strategy"])
        name_prefix, color, linestyle, marker, offsets = styles.get(
            strat,
            (strat, "#333333", "-", "^", {}),
        )
        ys = [0.0, *[float(row[f"kr_{c}"]) for c in cp_list]]
        curves = [[0.0, *c] for c in seed_curves.get(strat, [])]
        if curves:
            mins = [min(c[i] for c in curves) for i in range(len(xs))]
            maxs = [max(c[i] for c in curves) for i in range(len(xs))]
            ax.fill_between(x_pos, mins, maxs, color=color, alpha=0.14)

        label = f"{name_prefix} (AUC = {float(row['auc_norm']):.4f})"
        ax.plot(
            x_pos,
            ys,
            color=color,
            linestyle=linestyle,
            marker=marker,
            linewidth=2.0,
            markersize=6.0,
            label=label,
            zorder=4,
        )

        for idx, c in enumerate(cp_list, start=1):
            if c in offsets:
                ax.annotate(
                    f"{ys[idx]:.1%}",
                    (x_pos[idx], ys[idx]),
                    textcoords="offset points",
                    xytext=offsets[c],
                    ha="center",
                    va="center",
                    fontsize=8.2,
                    color=color,
                    fontweight="bold",
                    bbox={
                        "boxstyle": "round,pad=0.18",
                        "facecolor": "white",
                        "edgecolor": "none",
                        "alpha": 0.9,
                    },
                    zorder=6,
                )

    ax.set_xlim(-0.22, len(xs) - 0.78)
    ax.set_ylim(0.0, 1.12)
    ax.set_xticks(x_pos)
    ax.set_xticklabels([str(x) for x in xs], fontsize=9.2)
    ax.set_xlabel("Execution Budget (runs per mutant; checkpoint spacing)", fontsize=10)
    ax.set_ylabel("Mean Mutation Kill Rate (5 seeds)", fontsize=10)
    title_txt = (
        "E3 (RQ3): Kill Rate vs. Budget — S1 vs. S2_ctrl & S2 (B3)"
        if any(str(r["strategy"]) == "S2_ctrl" for r in summary_rows)
        else "E3 (RQ3): Kill Rate vs. Budget — S1 Stratified vs. S2 (B3) Random Cut"
    )
    ax.set_title(title_txt, fontsize=11)
    ax.yaxis.grid(True, linestyle="--", alpha=0.45)
    ax.xaxis.grid(True, linestyle=":", alpha=0.35)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower right", fontsize=9.0, frameon=True)

    fig.tight_layout()
    fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})
    fig.savefig(out_png, format="png", dpi=300)
    plt.close(fig)
    return out_pdf, out_png


def plot_e4_false_alarms(
    cell_rows: list[dict[str, Any]],
    dld_reference: float,
    out_pdf: Path,
    out_png: Path | None = None,
) -> tuple[Path, Path]:
    """Render 1x2 false-alarm grid with 95% Wilson CIs for MR and B2 across N0-N3 and Z0-Z2."""
    if out_png is None:
        out_png = out_pdf.with_suffix(".png")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    norm_levels = ("N0", "N1", "N2", "N3")
    noise_styles: tuple[tuple[str, str, str, str | None, float], ...] = (
        ("Z0", "Z0 (No Noise)", "#4c78a8", None, -0.25),
        ("Z1", "Z1 (Moderate Noise)", "#f58518", "//", 0.0),
        ("Z2", "Z2 (Strong Noise)", "#e45756", "..", 0.25),
    )

    lookup: dict[tuple[str, str, str], dict[str, Any]] = {
        (str(r["oracle"]), str(r["noise_level"]), str(r["norm_level"])): r
        for r in cell_rows
    }

    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.5), sharey=True)
    x = np.arange(len(norm_levels), dtype=float)
    width = 0.25

    for ax, (oracle, panel_title) in zip(
        axes,
        (("MR", "MR Suite (MR1-MR5)"), ("B2", "B2 (DLD-Style Surface UI)")),
    ):
        for z_code, z_label, color, hatch, offset in noise_styles:
            rates: list[float] = []
            err_low: list[float] = []
            err_high: list[float] = []
            for n_lvl in norm_levels:
                row = lookup[(oracle, z_code, n_lvl)]
                rate = float(row["false_alarm_rate"])
                ci_lo = float(row["wilson_ci_low"])
                ci_hi = float(row["wilson_ci_high"])
                rates.append(rate)
                err_low.append(max(0.0, rate - ci_lo))
                err_high.append(max(0.0, ci_hi - rate))

            bars = ax.bar(
                x + offset,
                rates,
                width,
                yerr=[err_low, err_high],
                capsize=2.5,
                label=z_label,
                color=color,
                edgecolor="#222222",
                linewidth=0.6,
                hatch=hatch,
                error_kw={"elinewidth": 0.9, "ecolor": "#222222"},
            )
            for bar, rate, ci_hi in zip(bars, rates, [float(lookup[(oracle, z_code, n_lvl)]["wilson_ci_high"]) for n_lvl in norm_levels]):
                if rate > 0.0:
                    ax.text(
                        bar.get_x() + bar.get_width() / 2.0,
                        max(rate, ci_hi) + 0.02,
                        f"{rate:.0%}",
                        ha="center",
                        va="bottom",
                        fontsize=6.5,
                        rotation=90,
                    )

        ax.axhline(
            dld_reference,
            color="#222222",
            linestyle="--",
            linewidth=1.1,
            label=f"DLD Reference ({dld_reference:.1%})",
        )
        ax.set_title(panel_title, fontsize=10.5)
        ax.set_xticks(x)
        ax.set_xticklabels(norm_levels, fontsize=9.0)
        ax.set_xlabel("Normalization Level", fontsize=9.5)
        ax.set_ylim(0.0, 1.15)
        ax.yaxis.grid(True, linestyle="--", alpha=0.45)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[0].set_ylabel("False-Alarm Rate (Golden Workflows A & B)", fontsize=9.5)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.96), ncol=4, fontsize=8.5, frameon=True)
    fig.suptitle("E4 (RQ4): False Alarms vs. Normalization (N0-N3) and Noise (Z0-Z2)", fontsize=11, y=0.995)
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.89))
    fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})
    fig.savefig(out_png, format="png", dpi=300)
    plt.close(fig)
    return out_pdf, out_png


def plot_e4_component_ablation(
    ablation_rows: list[dict[str, Any]],
    dld_reference: float,
    out_pdf: Path,
    out_png: Path | None = None,
) -> tuple[Path, Path]:
    """Render 1x2 leave-one-out normalization ablation chart across Z0-Z2 with 95% Wilson CIs."""
    if out_png is None:
        out_png = out_pdf.with_suffix(".png")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    profiles: tuple[tuple[str, str], ...] = (
        ("N3_no_timestamps", "-Timestamps"),
        ("N3_no_ids", "-IDs/Inv."),
        ("N3_no_tokens", "-Tok./Nonce"),
        ("N3_no_unordered", "-Unordered"),
        ("N3", "Full N3"),
    )
    noise_styles: tuple[tuple[str, str, str, str | None, float], ...] = (
        ("Z0", "Z0 (No Noise)", "#4c78a8", None, -0.25),
        ("Z1", "Z1 (Moderate Noise)", "#f58518", "//", 0.0),
        ("Z2", "Z2 (Strong Noise)", "#e45756", "..", 0.25),
    )

    lookup: dict[tuple[str, str, str], dict[str, Any]] = {
        (str(r["oracle"]), str(r["noise_level"]), str(r["norm_profile"])): r
        for r in ablation_rows
    }

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6), sharey=True)
    x = np.arange(len(profiles), dtype=float)
    width = 0.25

    for ax, (oracle, panel_title) in zip(
        axes,
        (("MR", "MR Suite (MR1-MR5)"), ("B2", "B2 (DLD-Style Surface UI)")),
    ):
        for z_code, z_label, color, hatch, offset in noise_styles:
            rates: list[float] = []
            err_low: list[float] = []
            err_high: list[float] = []
            ci_highs: list[float] = []
            for p_code, _ in profiles:
                row = lookup[(oracle, z_code, p_code)]
                rate = float(row["false_alarm_rate"])
                ci_lo = float(row["wilson_ci_low"])
                ci_hi = float(row["wilson_ci_high"])
                rates.append(rate)
                ci_highs.append(ci_hi)
                err_low.append(max(0.0, rate - ci_lo))
                err_high.append(max(0.0, ci_hi - rate))

            bars = ax.bar(
                x + offset,
                rates,
                width,
                yerr=[err_low, err_high],
                capsize=2.5,
                label=z_label,
                color=color,
                edgecolor="#222222",
                linewidth=0.6,
                hatch=hatch,
                error_kw={"elinewidth": 0.9, "ecolor": "#222222"},
            )
            for bar, rate, ci_hi in zip(bars, rates, ci_highs):
                if rate > 0.0:
                    ax.text(
                        bar.get_x() + bar.get_width() / 2.0,
                        max(rate, ci_hi) + 0.02,
                        f"{rate:.0%}",
                        ha="center",
                        va="bottom",
                        fontsize=6.5,
                        rotation=90,
                    )

        ax.axhline(
            dld_reference,
            color="#222222",
            linestyle="--",
            linewidth=1.1,
            label=f"DLD Reference ({dld_reference:.1%})",
        )
        ax.set_title(panel_title, fontsize=10.5)
        ax.set_xticks(x)
        ax.set_xticklabels([lbl for _, lbl in profiles], fontsize=8.5)
        ax.set_xlabel("Normalization Ablation Profile", fontsize=9.5)
        ax.set_ylim(0.0, 1.15)
        ax.yaxis.grid(True, linestyle="--", alpha=0.45)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[0].set_ylabel("False-Alarm Rate (Golden Workflows A & B)", fontsize=9.5)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.96), ncol=4, fontsize=8.5, frameon=True)
    fig.suptitle("E4 Component-Wise Normalization Ablation (Leave-One-Out vs. Full N3)", fontsize=11, y=0.995)
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.89))
    fig.savefig(out_pdf, format="pdf", metadata={"CreationDate": None})
    fig.savefig(out_png, format="png", dpi=300)
    plt.close(fig)
    return out_pdf, out_png
