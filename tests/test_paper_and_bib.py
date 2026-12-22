"""Wave 3 verification tests for BibTeX provenance, 8-page CCIS manuscript, and CSV sync."""

from __future__ import annotations

import csv
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parent.parent
PAPER_DIR = ROOT / "paper"
TEX_PATH = PAPER_DIR / "paper.tex"
BIB_PATH = PAPER_DIR / "references.bib"
PDF_PATH = PAPER_DIR / "paper.pdf"

EXPECTED_BIB_KEYS = {
    "chen2018",
    "segura2016",
    "riganelli2020",
    "riganelli2019",
    "guo2022",
    "shan2016",
    "resume2026",
    "surbatovich2020",
    "dahiya2018",
    "chan2006",
    "mstwi",
    "zhang2020",
    "temporal",
    "dbos",
}


def _load_csv(name: str) -> list[dict[str, str]]:
    with (ROOT / "tables" / name).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _parse_bib_entries(bib_text: str) -> dict[str, str]:
    entries: dict[str, str] = {}
    matches = list(re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", bib_text))
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(bib_text)
        entries[m.group(2)] = bib_text[start:end]
    return entries


def test_references_bib_complete_and_verified() -> None:
    bib_text = BIB_PATH.read_text(encoding="utf-8")
    low = bib_text.lower()
    assert "to be verified" not in low
    assert "and others" not in low
    assert "anonymous" not in low

    entries = _parse_bib_entries(bib_text)
    assert set(entries.keys()) == EXPECTED_BIB_KEYS
    for key, body in entries.items():
        body_low = body.lower()
        assert re.search(r"\bauthor\s*=", body_low), f"{key} missing author"
        assert re.search(r"\btitle\s*=", body_low), f"{key} missing title"
        assert re.search(r"\byear\s*=", body_low), f"{key} missing year"
        has_doi = re.search(r"\bdoi\s*=", body_low) is not None
        has_url = re.search(r"\burl\s*=", body_low) is not None
        assert has_doi or has_url, f"{key} missing doi/url"


def test_paper_tex_no_tbd_cites_all_and_anonymous() -> None:
    tex = TEX_PATH.read_text(encoding="utf-8")
    assert "\\tbd" not in tex
    assert "`" not in tex
    assert "Boundary-State-Guided Metamorphic Testing of Session Resumption in Digital Workflows" in tex
    assert "\\author{First Author\\inst{1}}" in tex
    assert "\\authorrunning{F. Author}" in tex
    assert "\\email{author@institution.example}" in tex

    home_user = Path.home().name
    for forbidden in ("/Users/", "/home/", home_user):
        assert forbidden not in tex
        assert forbidden not in BIB_PATH.read_text(encoding="utf-8")

    cited: set[str] = set()
    for match in re.findall(r"\\cite\{([^}]+)\}", tex):
        for k in match.split(","):
            cited.add(k.strip())
    assert cited == EXPECTED_BIB_KEYS

    fig_widths = re.findall(r"\\includegraphics\[width=([0-9.]+)\\textwidth\]\{([^}]+)\}", tex)
    assert len(fig_widths) == 3, f"Expected 3 figures with width=..., got {fig_widths}"
    for w_str, rel_fig in fig_widths:
        assert float(w_str) >= 0.62, f"Figure {rel_fig} width {w_str} < 0.62\\textwidth"
        fig_path = (PAPER_DIR / rel_fig).resolve()
        assert fig_path.is_file(), f"Missing embedded figure: {rel_fig}"
        assert fig_path.suffix == ".pdf"


def test_paper_numbers_match_csv_tables_and_docs() -> None:
    tex = TEX_PATH.read_text(encoding="utf-8")

    # E1 table & 120-round stress count
    e1_rows = _load_csv("e1.csv")
    e1_a_full = next(r for r in e1_rows if r["workflow"] == "A" and r["config"] == "full")
    e1_b_full = next(r for r in e1_rows if r["workflow"] == "B" and r["config"] == "full")
    assert e1_a_full["mean_structural_ratio"] in tex
    assert e1_a_full["mean_buffered_ratio"] in tex
    assert e1_b_full["mean_structural_ratio"] in tex
    assert e1_b_full["mean_buffered_ratio"] in tex

    stress_rows = _load_csv("e1_stress_120.csv")
    total_checks = sum(int(r["checks_run"]) for r in stress_rows)
    assert f"{total_checks:,}" in tex
    e1_doc = (ROOT / "docs" / "E1_Results_Summary.md").read_text(encoding="utf-8")
    assert f"{total_checks:,}" in e1_doc

    # E2 overall, B5 & Exact McNemar stats
    e2_rows = {r["config"]: r for r in _load_csv("e2_overall.csv")}
    for cfg, tok in (("MR", "100.0\\%"), ("B1", "0.0\\%"), ("B2", "44.1\\%"), ("B4", "52.9\\%"), ("B5", "61.8\\%")):
        assert tok in tex or e2_rows[cfg]["kill_rate_pct"].replace("%", "\\%") in tex
    assert "5.24" in tex and "178" in tex and "1,700" in tex and "5,728" in tex and "4,833" in tex and "3,928" in tex
    # Check the published table precision and bind each rate to its row.
    for cfg, row in e2_rows.items():
        assert re.search(
            rf"{cfg}\s*&\s*{row['killed']}/{row['n_mutants']}\s*&\s*"
            + re.escape(f"{float(row['kill_rate']) * 100:.1f}\\%"), tex
        ), cfg

    e2_stats = {r["comparison"]: r for r in _load_csv("e2_stats.csv") if r["metric"] == "kill_rate"}
    assert e2_stats["MR vs B2"]["test_method"] == "exact_mcnemar"
    assert e2_stats["MR vs B5"]["test_method"] == "exact_mcnemar"
    assert f"{float(e2_stats['MR vs B2']['a12']):.3f}" in tex
    assert f"{float(e2_stats['MR vs B4']['a12']):.3f}" in tex
    assert f"{float(e2_stats['MR vs B5']['a12']):.3f}" in tex

    e2_ablation = {r["config"]: r for r in _load_csv("e2_mr_ablation.csv")}
    assert int(e2_ablation["MR_no_MR2"]["mutants_lost_vs_mr"]) == 3
    assert int(e2_ablation["MR_no_MR3"]["mutants_lost_vs_mr"]) == 4
    assert int(e2_ablation["MR_no_MR4"]["mutants_lost_vs_mr"]) == 8
    assert int(e2_ablation["MR_no_MR5"]["mutants_lost_vs_mr"]) == 1

    # E3 frozen 5-seed, 30-seed sensitivity & controlled S1 vs S2_ctrl
    e3_rows = {r["strategy"]: r for r in _load_csv("e3.csv")}
    assert f"{float(e3_rows['S1']['auc_norm']):.4f}" in tex
    assert f"{float(e3_rows['S2']['auc_norm']):.4f}" in tex

    e3_30 = {r["strategy"]: r for r in _load_csv("e3_sensitivity_30seeds.csv")}
    e3_30_stats = next(r for r in _load_csv("e3_sensitivity_stats.csv") if r["metric"] == "auc_norm")
    assert f"{float(e3_30['S1']['auc_norm']):.4f}" in tex
    assert f"{float(e3_30['S2']['auc_norm']):.4f}" in tex
    assert f"{float(e3_30_stats['p_value_holm']):.4f}" in tex

    e3_ctrl30 = {r["strategy"]: r for r in _load_csv("e3_controlled_30seeds.csv")}
    e3_ctrl30_auc = next(
        r for r in _load_csv("e3_controlled_stats.csv")
        if r["comparison"] == "S1 vs S2_ctrl (30 seeds)" and r["metric"] == "auc_norm"
    )
    assert f"{float(e3_ctrl30['S2_ctrl']['auc_norm']):.4f}" in tex
    assert f"{float(e3_ctrl30_auc['diff_mean']):.4f}" in tex
    assert f"{float(e3_ctrl30_auc['p_value_holm']):.4f}" in tex

    # E4 golden cells, component profiles and descriptive safety counts.
    e4_rows = {(r["oracle"], r["noise_level"], r["norm_level"]): r for r in _load_csv("e4.csv")}
    assert e4_rows[("B2", "Z1", "N0")]["false_alarm_rate"] in tex
    assert e4_rows[("B2", "Z1", "N1")]["false_alarm_rate"] in tex
    assert e4_rows[("B2", "Z1", "N2")]["false_alarm_rate"] in tex
    assert "[0.0000,0.0095]" in tex or "[0.0000, 0.0095]" in tex

    e4_comp = {(r["oracle"], r["noise_level"], r["norm_profile"]): r for r in _load_csv("e4_component_ablation.csv")}
    assert f"{float(e4_comp[('MR', 'Z2', 'N3_no_unordered')]['false_alarm_rate']) * 100:.2f}" in tex
    assert "12.75" in tex and f"{float(e4_comp[('B2', 'Z2', 'N3_no_unordered')]['false_alarm_rate']) * 100:.2f}" == "12.75"

    safety_rows = _load_csv("e4_safety_check.csv")
    assert len(safety_rows) == 102
    assert sum(int(r["masked_by_n3"]) for r in safety_rows) == 0
    detected = sum(int(r['n3_killed']) == 1 and int(r['biz_fault_attributed']) == 1 for r in safety_rows)
    assert f"{detected}/{len(safety_rows)} combinations" in tex
    assert "pooled counts are descriptive" in tex
    supp_tex = (PAPER_DIR / "supplementary.tex").read_text(encoding="utf-8")
    summary = next(r for r in _load_csv("e4_masking_summary.csv") if r['noise_level'] == 'ALL')
    nominal_ci = f"[{float(summary['masking_wilson_ci_low']):.4f},{float(summary['masking_wilson_ci_high']):.4f}]"
    assert nominal_ci in supp_tex
    assert "ALL-row intervals are provided for provenance only" in supp_tex


def test_supplementary_pdf_exists_and_clean() -> None:
    supp_pdf = PAPER_DIR / "supplementary.pdf"
    assert supp_pdf.is_file()
    assert supp_pdf.read_bytes().startswith(b"%PDF-")
    txt_res = subprocess.run(["pdftotext", str(supp_pdf), "-"], capture_output=True, text=True, check=True)
    assert "[?]" not in txt_res.stdout
    assert "/Users/" not in txt_res.stdout
    assert "M02_A_eq" in txt_res.stdout
    assert "M18_B_eq" in txt_res.stdout


def test_paper_pdf_exists_and_is_exact_8_pages() -> None:
    assert PDF_PATH.is_file()
    data = PDF_PATH.read_bytes()
    assert data.startswith(b"%PDF-")

    res = subprocess.run(["pdfinfo", str(PDF_PATH)], capture_output=True, text=True, check=True)
    m = re.search(r"^Pages:\s+(\d+)\s*$", res.stdout, flags=re.MULTILINE)
    assert m is not None, res.stdout
    assert int(m.group(1)) == 8, f"Expected 8 pages, got {m.group(1)}"

    # Confirm 0 '?' unresolved citations in extracted PDF text
    txt_res = subprocess.run(["pdftotext", str(PDF_PATH), "-"], capture_output=True, text=True, check=True)
    assert "[?]" not in txt_res.stdout
    assert "TBD:" not in txt_res.stdout
