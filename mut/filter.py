"""50-input equivalent-mutant filter and witness manifest writer."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from base.baselines import check_b1_end_to_end
from gen.cuts import get_valid_cuts
from gen.inputs import generate_inputs
from mr.relations import CheckResult, check_mr1, check_mr2, check_mr3, check_mr4, check_mr5
from mut.operators import build_generated_mutants
from mut.patterns import build_pattern_mutants
from mut.registry import MutantSpec

MANIFEST_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "operator_id",
    "workflow",
    "fault_class",
    "expected_mrs",
    "is_equivalent_candidate",
    "n_screening_inputs",
    "valid",
    "status",
    "witness_check",
    "witness_input_idx",
    "witness_cuts",
    "witness_diff_fields",
    "description",
)


@dataclass(frozen=True)
class MutantManifestRow:
    """Screening outcome and witness record for a single mutant."""

    mutant_id: str
    operator_id: str
    workflow: str
    fault_class: str
    expected_mrs: str
    is_equivalent_candidate: int
    n_screening_inputs: int
    valid: int
    status: str
    witness_check: str
    witness_input_idx: str
    witness_cuts: str
    witness_diff_fields: str
    description: str

    def to_row(self) -> list[Any]:
        return [
            self.mutant_id,
            self.operator_id,
            self.workflow,
            self.fault_class,
            self.expected_mrs,
            self.is_equivalent_candidate,
            self.n_screening_inputs,
            self.valid,
            self.status,
            self.witness_check,
            self.witness_input_idx,
            self.witness_cuts,
            self.witness_diff_fields,
            self.description,
        ]


def get_all_mutants() -> list[MutantSpec]:
    """Return the full pool of 36 mutants (30 generated M01-M21 + 6 pattern P01-P06)."""
    return build_generated_mutants() + build_pattern_mutants()


def find_witness_for_mutant(
    spec: MutantSpec,
    inputs: Sequence[dict[str, Any]],
    norm_level: str = "N3",
    clock_seed_base: int = 1000,
) -> tuple[str, int, str, list[str]] | None:
    """Probe uninterrupted + MR1/MR3/MR4/MR2 across ``inputs`` to find first observable witness."""
    bf, sf = spec.make_factories()

    for inp_idx, inp in enumerate(inputs):
        seed = clock_seed_base + inp_idx * 17
        res_b1 = check_b1_end_to_end(
            workflow_id=spec.workflow,
            input_data=inp,
            clock_seed=seed,
            mutant_backend_factory=bf,
            mutant_session_factory=sf,
            norm_level=norm_level,
        )
        if res_b1.killed:
            return ("B1", inp_idx, "none", res_b1.diff_fields)

        cuts = get_valid_cuts(spec.workflow, inp)
        for cp in cuts:
            cut_seed = seed + cp.cut_k
            for mr_name, checker in (
                ("MR1", check_mr1),
                ("MR3", check_mr3),
                ("MR4", check_mr4),
                ("MR5", check_mr5),
            ):
                res: CheckResult = checker(
                    workflow_id=spec.workflow,
                    input_data=inp,
                    cut_k=cp.cut_k,
                    norm_level=norm_level,
                    clock_seed=cut_seed,
                    backend_factory=bf,
                    session_factory=sf,
                )
                if res.killed:
                    return (mr_name, inp_idx, str(cp.cut_k), res.diff_fields)

        cut_ids = [c.cut_k for c in cuts]
        for i in range(len(cut_ids)):
            for j in range(i + 1, len(cut_ids)):
                chain = [cut_ids[i], cut_ids[j]]
                res_mr2 = check_mr2(
                    workflow_id=spec.workflow,
                    input_data=inp,
                    cut_chain=chain,
                    norm_level=norm_level,
                    clock_seed=seed + cut_ids[i] * 10 + cut_ids[j],
                    backend_factory=bf,
                    session_factory=sf,
                )
                if res_mr2.killed:
                    return ("MR2", inp_idx, ",".join(str(k) for k in chain), res_mr2.diff_fields)

    return None


_SINGLE_CUT_CHECKERS = {
    "MR1": check_mr1,
    "MR3": check_mr3,
    "MR4": check_mr4,
    "MR5": check_mr5,
}


def verify_manifest_witnesses(
    manifest_rows: Sequence[MutantManifestRow],
    pool: Sequence[MutantSpec],
    n_inputs: int = 50,
    base_seed: int = 20261207,
    norm_level: str = "N3",
) -> None:
    """Replay every valid witness and verify removed candidates yield 0 kills across screening inputs."""
    spec_by_id = {spec.mutant_id: spec for spec in pool}
    inputs_by_wf = {
        "A": generate_inputs("A", n_inputs, seed=base_seed + 5100),
        "B": generate_inputs("B", n_inputs, seed=base_seed + 5200),
    }
    clock_seed_base = base_seed + 6000

    for row in manifest_rows:
        spec = spec_by_id[row.mutant_id]
        wf_inputs = inputs_by_wf[spec.workflow]
        if row.valid == 1:
            bf, sf = spec.make_factories()
            inp_idx = int(row.witness_input_idx)
            inp = wf_inputs[inp_idx]
            seed = clock_seed_base + inp_idx * 17
            if row.witness_check == "B1":
                res = check_b1_end_to_end(
                    workflow_id=spec.workflow,
                    input_data=inp,
                    clock_seed=seed,
                    mutant_backend_factory=bf,
                    mutant_session_factory=sf,
                    norm_level=norm_level,
                )
            elif row.witness_check in _SINGLE_CUT_CHECKERS:
                cut_k = int(row.witness_cuts)
                res = _SINGLE_CUT_CHECKERS[row.witness_check](
                    workflow_id=spec.workflow,
                    input_data=inp,
                    cut_k=cut_k,
                    norm_level=norm_level,
                    clock_seed=seed + cut_k,
                    backend_factory=bf,
                    session_factory=sf,
                )
            elif row.witness_check == "MR2":
                chain = [int(k) for k in row.witness_cuts.split(",")]
                res = check_mr2(
                    workflow_id=spec.workflow,
                    input_data=inp,
                    cut_chain=chain,
                    norm_level=norm_level,
                    clock_seed=seed + chain[0] * 10 + chain[1],
                    backend_factory=bf,
                    session_factory=sf,
                )
            else:
                raise AssertionError(f"Unsupported witness_check={row.witness_check!r} for {row.mutant_id}")

            if res.killed != 1:
                raise AssertionError(f"Witness replay failed for {row.mutant_id}: {row}")
            actual_diffs = ";".join(res.diff_fields)
            if actual_diffs != row.witness_diff_fields:
                raise AssertionError(
                    f"Witness diff mismatch for {row.mutant_id}: expected {row.witness_diff_fields!r}, got {actual_diffs!r}"
                )
        else:
            extra_witness = find_witness_for_mutant(
                spec,
                wf_inputs,
                norm_level=norm_level,
                clock_seed_base=clock_seed_base,
            )
            if extra_witness is not None:
                raise AssertionError(
                    f"Equivalent-removed mutant {row.mutant_id} unexpectedly killed by {extra_witness}"
                )


def screen_all_mutants(
    mutants: Sequence[MutantSpec] | None = None,
    n_inputs: int = 50,
    base_seed: int = 20261207,
    norm_level: str = "N3",
    manifest_out: Path | None = None,
) -> tuple[list[MutantManifestRow], list[MutantSpec]]:
    """Screen mutants across ``n_inputs`` random inputs, remove equivalents, and write manifest CSV."""
    pool = list(mutants) if mutants is not None else get_all_mutants()
    inputs_by_wf = {
        "A": generate_inputs("A", n_inputs, seed=base_seed + 5100),
        "B": generate_inputs("B", n_inputs, seed=base_seed + 5200),
    }

    manifest_rows: list[MutantManifestRow] = []
    valid_mutants: list[MutantSpec] = []

    for spec in pool:
        wf_inputs = inputs_by_wf[spec.workflow]
        witness = find_witness_for_mutant(
            spec,
            wf_inputs,
            norm_level=norm_level,
            clock_seed_base=base_seed + 6000,
        )
        if witness is not None:
            w_check, w_idx, w_cuts, w_diffs = witness
            valid_mutants.append(spec)
            manifest_rows.append(
                MutantManifestRow(
                    mutant_id=spec.mutant_id,
                    operator_id=spec.operator_id,
                    workflow=spec.workflow,
                    fault_class=spec.fault_class,
                    expected_mrs=";".join(spec.expected_mrs),
                    is_equivalent_candidate=int(spec.is_equivalent_candidate),
                    n_screening_inputs=n_inputs,
                    valid=1,
                    status="valid",
                    witness_check=w_check,
                    witness_input_idx=str(w_idx),
                    witness_cuts=w_cuts,
                    witness_diff_fields=";".join(w_diffs),
                    description=spec.description,
                )
            )
        else:
            manifest_rows.append(
                MutantManifestRow(
                    mutant_id=spec.mutant_id,
                    operator_id=spec.operator_id,
                    workflow=spec.workflow,
                    fault_class=spec.fault_class,
                    expected_mrs=";".join(spec.expected_mrs),
                    is_equivalent_candidate=int(spec.is_equivalent_candidate),
                    n_screening_inputs=n_inputs,
                    valid=0,
                    status="equivalent_removed",
                    witness_check="",
                    witness_input_idx="",
                    witness_cuts="",
                    witness_diff_fields="",
                    description=spec.description,
                )
            )

    verify_manifest_witnesses(
        manifest_rows=manifest_rows,
        pool=pool,
        n_inputs=n_inputs,
        base_seed=base_seed,
        norm_level=norm_level,
    )

    if manifest_out is not None:
        manifest_out.parent.mkdir(parents=True, exist_ok=True)
        with manifest_out.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(MANIFEST_COLUMNS)
            for row in manifest_rows:
                writer.writerow(row.to_row())

    if len(valid_mutants) < 20:
        raise AssertionError(
            f"Expected >= 20 valid non-equivalent mutants, found {len(valid_mutants)}"
        )

    return manifest_rows, valid_mutants
