"""Independent specification oracle audit for all 36 workflow mutants.

This module intentionally does NOT import or call ``mr.relations`` (no MR1-MR5
and no continuous-execution ``W(x)`` reference). Instead, every contract is
checked directly against the pure-function specification ``sut.reference.reference_observe``
and explicit functional contracts for continuation, authorization, idempotency,
and RFC 8259 key-order-independent JSON deserialization.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Sequence

from gen.cuts import execute_prefix_steps, get_step_payload, get_valid_cuts, steps_for_input
from gen.inputs import generate_inputs
from mr.normalize import diff_normalized_obs, normalize_obs
from mut.operators import build_generated_mutants
from mut.patterns import build_pattern_mutants
from mut.registry import MutantSpec
import sut as sut_pkg
from sut.clock import FakeClock
from sut.inspection import check_persistent_invariants, snapshot_persistent_state
from sut.reference import reference_observe

AUDIT_COLUMNS: tuple[str, ...] = (
    "mutant_id",
    "operator_id",
    "workflow",
    "fault_class",
    "origin_category",
    "source_reference",
    "status",
    "independent_spec_violated",
    "independent_input_idx",
    "independent_cuts",
    "independent_diff_fields",
    "mr_detector",
    "fault_behavior",
    "equivalence_or_fault_justification",
)

PATTERN_SOURCES: dict[str, str] = {
    "P01": "Pattern-inspired: Android lifecycle view-only loss archetype (Shan et al., OOPSLA 2016; Riganelli et al., MSR 2019/ISSTA 2020); no direct commit replay",
    "P02": "Pattern-inspired: Post-commit restart duplicate-effect archetype (Khan, arXiv 2026; Temporal/DBOS docs 2026); no direct commit replay",
    "P03": "Pattern-inspired: Checkpoint schema-evolution coercion fault (Temporal/DBOS versioning docs 2026); no direct commit replay",
    "P04": "Pattern-inspired: Screen-rotation attachment/media loss archetype (Riganelli et al., MSR 2019/ISSTA 2020; Guo et al., ISSTA 2022); no direct commit replay",
    "P05": "Pattern-inspired: Timeout retry lost idempotency key archetype (Khan, arXiv 2026); no direct commit replay",
    "P06": "Pattern-inspired: Repeated-resume split-brain duplicate commit archetype (Khan, arXiv 2026; Temporal docs 2026); no direct commit replay",
}

EQUIVALENCE_JUSTIFICATIONS: dict[str, str] = {
    "M02_A_eq": (
        "Semantic equivalence proof: _M02AEqWorkflowA only overrides save_all() to blank "
        "ui_buffers['raw_attachment_buffer']. Neither save() (which serializes B_k=(I,D,P,R) "
        "including the SHA-256 file_hash), nor restore(), nor run_step(), nor observe(), nor "
        "SubmissionStore.submit() reads save_all() or raw_attachment_buffer after step 3 hashes "
        "raw_content. Therefore every reachable observable state Obs_N3 is bit-identical to golden WorkflowA."
    ),
    "M18_B_eq": (
        "Semantic equivalence proof: _M18BEqWorkflowB only injects the benign top-level key "
        "snapshot['schema_version'] = 1 inside save(). WorkflowB.restore() accesses exclusively "
        "keys {'I','D','P','R'} and ignores unknown metadata keys, leaving all session fields, "
        "SQLiteLedger rows, and final observations Obs_N3 bit-identical to golden WorkflowB."
    ),
}

_MR_EXPECTED_LABEL: dict[str, str] = {
    "SPEC_CONT_1": "MR1",
    "SPEC_CONT_2": "MR2",
    "SPEC_AUTH": "MR3",
    "SPEC_IDEMP": "MR4",
    "SPEC_JSON": "MR5",
}


@dataclass(frozen=True)
class AuditRow:
    """Independent specification oracle verdict for one mutant."""

    mutant_id: str
    operator_id: str
    workflow: str
    fault_class: str
    origin_category: str
    source_reference: str
    status: str
    independent_spec_violated: str
    independent_input_idx: str
    independent_cuts: str
    independent_diff_fields: str
    mr_detector: str
    fault_behavior: str
    equivalence_or_fault_justification: str

    def to_row(self) -> list[str]:
        return [
            self.mutant_id,
            self.operator_id,
            self.workflow,
            self.fault_class,
            self.origin_category,
            self.source_reference,
            self.status,
            self.independent_spec_violated,
            self.independent_input_idx,
            self.independent_cuts,
            self.independent_diff_fields,
            self.mr_detector,
            self.fault_behavior,
            self.equivalence_or_fault_justification,
        ]


def _make_clock(clock_seed: int) -> FakeClock:
    clock = FakeClock()
    if clock_seed:
        clock.advance(clock_seed % 86400)
    return clock


def _close_backend(backend: Any) -> None:
    close_fn = getattr(backend, "close", None)
    if callable(close_fn):
        close_fn()


def _backend_effect_count(workflow_id: str, backend: Any, input_data: dict[str, Any]) -> int:
    if workflow_id == "A":
        return int(backend.count())
    s1 = input_data["steps"][1] if 1 in input_data["steps"] else input_data["steps"]["1"]
    snap = backend.get_snapshot(str(s1["customer_id"]), str(s1["warehouse_id"]))
    return int(snap["ledger_count"])


def _run_remaining(sut_inst: Any, input_data: dict[str, Any], remaining: int) -> str | None:
    for _ in range(remaining):
        next_step = sut_inst.get_next_step()
        if next_step is None:
            break
        payload = get_step_payload(input_data, next_step)
        if payload is None:
            return f"invalid_next_step:{next_step}"
        sut_inst.run_step(next_step, payload)
    return None


def _permute_json_keys(snapshot: dict[str, Any]) -> dict[str, Any]:
    order = ("R", "P", "I", "D")
    reordered: dict[str, Any] = {}
    ordered_keys = [k for k in order if k in snapshot]
    remaining = [k for k in reversed(list(snapshot.keys())) if k not in ordered_keys]
    for key in ordered_keys + remaining:
        val = snapshot[key]
        if isinstance(val, dict):
            reordered[key] = {sk: val[sk] for sk in reversed(list(val.keys()))}
        else:
            reordered[key] = val
    return json.loads(json.dumps(reordered, sort_keys=False))


def _check_spec_cont_1(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    clock_seed: int,
    bf: Any,
    sf: Any,
    ref_norm: dict[str, Any],
    norm_level: str,
) -> list[str]:
    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        m = len(steps_for_input(workflow_id, input_data))
        u, d = input_data["user_id"], input_data["device_id"]
        pre = sf(workflow_id, backend, clock, u, d, 0)
        j = execute_prefix_steps(pre, input_data, cut_k)
        snap = pre.save(cut_k)
        post = sf(workflow_id, backend, clock, u, d, 1)
        if not post.restore(snap, u, d):
            return ["restore_rejected"]
        err = _run_remaining(post, input_data, m - j)
        if err is not None:
            return ["invalid_next_step"]
        term_diffs = ["workflow_not_terminated"] if post.get_next_step() is not None else []
        post.finalize_resumed_session()
        obs = post.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs)
        return sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs, norm_level)) + inv_diffs + term_diffs))
    finally:
        _close_backend(backend)


def _check_spec_cont_2(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_chain: Sequence[int],
    clock_seed: int,
    bf: Any,
    sf: Any,
    ref_norm: dict[str, Any],
    norm_level: str,
) -> list[str]:
    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        valid_steps = steps_for_input(workflow_id, input_data)
        m = len(valid_steps)
        u, d = input_data["user_id"], input_data["device_id"]
        curr = sf(workflow_id, backend, clock, u, d, 0)
        executed = 0
        for idx, cut_k in enumerate(cut_chain):
            target_j = sum(1 for s in valid_steps if s <= cut_k)
            if idx == 0:
                executed = execute_prefix_steps(curr, input_data, cut_k)
            else:
                err = _run_remaining(curr, input_data, target_j - executed)
                if err is not None:
                    return ["invalid_next_step"]
                executed = target_j
            snap = curr.save(cut_k)
            nxt = sf(workflow_id, backend, clock, u, d, idx + 1)
            if not nxt.restore(snap, u, d):
                return ["restore_rejected"]
            curr = nxt
        err = _run_remaining(curr, input_data, m - executed)
        if err is not None:
            return ["invalid_next_step"]
        term_diffs = ["workflow_not_terminated"] if curr.get_next_step() is not None else []
        curr.finalize_resumed_session()
        obs = curr.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs)
        return sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs, norm_level)) + inv_diffs + term_diffs))
    finally:
        _close_backend(backend)


def _check_spec_auth(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    clock_seed: int,
    bf: Any,
    sf: Any,
    ref_norm: dict[str, Any],
    norm_level: str,
) -> list[str]:
    # (a) Authorized user on alt_device_id must succeed and match independent reference.
    clock_a = _make_clock(clock_seed)
    backend_a = bf(workflow_id, input_data, clock_a)
    try:
        m = len(steps_for_input(workflow_id, input_data))
        u, d, alt_d = input_data["user_id"], input_data["device_id"], input_data["alt_device_id"]
        pre_a = sf(workflow_id, backend_a, clock_a, u, d, 0)
        j = execute_prefix_steps(pre_a, input_data, cut_k)
        snap_a = pre_a.save(cut_k)
        post_a = sf(workflow_id, backend_a, clock_a, u, alt_d, 1)
        if not post_a.restore(snap_a, u, alt_d):
            return ["alt_device_restore_rejected"]
        err = _run_remaining(post_a, input_data, m - j)
        if err is not None:
            return ["invalid_next_step"]
        term_diffs = ["workflow_not_terminated"] if post_a.get_next_step() is not None else []
        post_a.finalize_resumed_session()
        obs_a = post_a.observe()
        inv_diffs_a = check_persistent_invariants(workflow_id, backend_a, obs_a)
        diffs_a = sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs_a, norm_level)) + inv_diffs_a + term_diffs))
        if diffs_a:
            return diffs_a
    finally:
        _close_backend(backend_a)

    # (b) Unauthorized other_user_id must be rejected on both original and other device without mutating persistent state.
    clock_b = _make_clock(clock_seed)
    backend_b = bf(workflow_id, input_data, clock_b)
    try:
        u, d = input_data["user_id"], input_data["device_id"]
        other_u, other_d = input_data["other_user_id"], input_data["other_device_id"]
        pre_b = sf(workflow_id, backend_b, clock_b, u, d, 0)
        execute_prefix_steps(pre_b, input_data, cut_k)
        snap_b = pre_b.save(cut_k)
        for attempt_idx, attempt_device in enumerate((d, input_data["alt_device_id"], other_d), start=1):
            before_state = snapshot_persistent_state(backend_b)
            post_b = sf(workflow_id, backend_b, clock_b, other_u, attempt_device, attempt_idx)
            try:
                accepted = post_b.restore(snap_b, other_u, attempt_device)
            except PermissionError:
                accepted = False
            after_state = snapshot_persistent_state(backend_b)
            diffs_b: list[str] = []
            if accepted:
                diffs_b.append("cross_user_restore_allowed")
            if after_state != before_state:
                diffs_b.append("unauthorized_store_mutation")
            if diffs_b:
                return sorted(diffs_b)
        return []
    finally:
        _close_backend(backend_b)


def _check_spec_idemp(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    clock_seed: int,
    bf: Any,
    sf: Any,
    ref_norm: dict[str, Any],
    norm_level: str,
) -> list[str]:
    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        m = len(steps_for_input(workflow_id, input_data))
        u, d = input_data["user_id"], input_data["device_id"]
        pre = sf(workflow_id, backend, clock, u, d, 0)
        j = execute_prefix_steps(pre, input_data, cut_k)
        snap = pre.save(cut_k)
        post = sf(workflow_id, backend, clock, u, d, 1)
        if not post.restore(snap, u, d):
            return ["restore_rejected"]
        err = _run_remaining(post, input_data, m - j)
        if err is not None:
            return ["invalid_next_step"]
        term_diffs = ["workflow_not_terminated"] if post.get_next_step() is not None else []
        post.finalize_resumed_session()
        before = normalize_obs(post.observe(), norm_level)
        post.replay_effect()
        post.replay_effect()
        obs_after = post.observe()
        after = normalize_obs(obs_after, norm_level)
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs_after)
        return sorted(set(diff_normalized_obs(ref_norm, after) + diff_normalized_obs(before, after) + inv_diffs + term_diffs))
    finally:
        _close_backend(backend)


def _check_spec_json(
    workflow_id: str,
    input_data: dict[str, Any],
    cut_k: int,
    clock_seed: int,
    bf: Any,
    sf: Any,
    ref_norm: dict[str, Any],
    norm_level: str,
) -> list[str]:
    clock = _make_clock(clock_seed)
    backend = bf(workflow_id, input_data, clock)
    try:
        m = len(steps_for_input(workflow_id, input_data))
        u, d = input_data["user_id"], input_data["device_id"]
        pre = sf(workflow_id, backend, clock, u, d, 0)
        j = execute_prefix_steps(pre, input_data, cut_k)
        snap = pre.save(cut_k)
        perm_snap = _permute_json_keys(snap)
        post = sf(workflow_id, backend, clock, u, d, 1)
        if not post.restore(perm_snap, u, d):
            return ["restore_rejected"]
        err = _run_remaining(post, input_data, m - j)
        if err is not None:
            return ["invalid_next_step"]
        term_diffs = ["workflow_not_terminated"] if post.get_next_step() is not None else []
        post.finalize_resumed_session()
        obs = post.observe()
        inv_diffs = check_persistent_invariants(workflow_id, backend, obs)
        return sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs, norm_level)) + inv_diffs + term_diffs))
    finally:
        _close_backend(backend)


def find_independent_witness(
    workflow_id: str,
    bf: Any,
    sf: Any,
    inputs: Sequence[dict[str, Any]],
    norm_level: str = "N3",
    clock_seed_base: int = 1000,
) -> tuple[str, int, str, list[str]] | None:
    """Probe target exclusively against pure-function reference & specification contracts."""
    for inp_idx, inp in enumerate(inputs):
        seed = clock_seed_base + inp_idx * 17
        ref_norm = normalize_obs(reference_observe(workflow_id, inp), norm_level)
        cuts = get_valid_cuts(workflow_id, inp)
        for cp in cuts:
            cut_seed = seed + cp.cut_k
            for spec_name, checker in (
                ("SPEC_CONT_1", _check_spec_cont_1),
                ("SPEC_AUTH", _check_spec_auth),
                ("SPEC_IDEMP", _check_spec_idemp),
                ("SPEC_JSON", _check_spec_json),
            ):
                diffs = checker(workflow_id, inp, cp.cut_k, cut_seed, bf, sf, ref_norm, norm_level)
                if diffs:
                    return (spec_name, inp_idx, str(cp.cut_k), diffs)

        cut_ids = [c.cut_k for c in cuts]
        for i in range(len(cut_ids)):
            for j in range(i + 1, len(cut_ids)):
                chain = [cut_ids[i], cut_ids[j]]
                diffs = _check_spec_cont_2(
                    workflow_id,
                    inp,
                    chain,
                    seed + cut_ids[i] * 10 + cut_ids[j],
                    bf,
                    sf,
                    ref_norm,
                    norm_level,
                )
                if diffs:
                    return ("SPEC_CONT_2", inp_idx, ",".join(str(k) for k in chain), diffs)
        for i in range(len(cut_ids)):
            for j in range(i + 1, len(cut_ids)):
                for k in range(j + 1, len(cut_ids)):
                    chain = [cut_ids[i], cut_ids[j], cut_ids[k]]
                    diffs = _check_spec_cont_2(
                        workflow_id,
                        inp,
                        chain,
                        seed + cut_ids[i] * 100 + cut_ids[j] * 10 + cut_ids[k],
                        bf,
                        sf,
                        ref_norm,
                        norm_level,
                    )
                    if diffs:
                        return ("SPEC_CONT_2", inp_idx, ",".join(str(c) for c in chain), diffs)
    return None


def _origin_and_source(spec: MutantSpec) -> tuple[str, str]:
    if spec.mutant_id in PATTERN_SOURCES:
        return ("pattern_inspired", PATTERN_SOURCES[spec.mutant_id])
    return (
        "operator_generated",
        f"Synthetic mutation operator {spec.operator_id} (fault class: {spec.fault_class})",
    )


def audit_all_mutants_independently(
    n_inputs: int = 50,
    stress_inputs: int = 200,
    base_seed: int = 20261207,
    norm_level: str = "N3",
    out_csv: Path | None = None,
) -> dict[str, Any]:
    """Audit golden A/B and all 36 mutants using ONLY independent specification contracts."""
    inputs_by_wf = {
        "A": generate_inputs("A", n_inputs, seed=base_seed + 5100),
        "B": generate_inputs("B", n_inputs, seed=base_seed + 5200),
    }
    stress_by_wf = {
        "A": generate_inputs("A", stress_inputs, seed=base_seed + 9100),
        "B": generate_inputs("B", stress_inputs, seed=base_seed + 9200),
    }
    clock_seed_base = base_seed + 6000

    # Verify golden SUTs pass 100% of independent specification contracts.
    for wf in ("A", "B"):
        g_witness = find_independent_witness(
            wf,
            sut_pkg.create_backend,
            sut_pkg.create_session,
            inputs_by_wf[wf],
            norm_level=norm_level,
            clock_seed_base=clock_seed_base,
        )
        if g_witness is not None:
            raise AssertionError(f"Golden workflow {wf} violated independent oracle: {g_witness}")

    pool = build_generated_mutants() + build_pattern_mutants()
    audit_rows: list[AuditRow] = []
    confirmed_faulty: list[str] = []
    confirmed_equivalent: list[str] = []

    for spec in pool:
        bf, sf = spec.make_factories()
        origin_cat, src_ref = _origin_and_source(spec)
        witness = find_independent_witness(
            spec.workflow,
            bf,
            sf,
            inputs_by_wf[spec.workflow],
            norm_level=norm_level,
            clock_seed_base=clock_seed_base,
        )
        if witness is not None:
            spec_name, inp_idx, cuts_str, diffs = witness
            confirmed_faulty.append(spec.mutant_id)
            if spec.is_equivalent_candidate:
                raise AssertionError(
                    f"Equivalent candidate {spec.mutant_id} unexpectedly failed independent oracle: {witness}"
                )
            audit_rows.append(
                AuditRow(
                    mutant_id=spec.mutant_id,
                    operator_id=spec.operator_id,
                    workflow=spec.workflow,
                    fault_class=spec.fault_class,
                    origin_category=origin_cat,
                    source_reference=src_ref,
                    status="faulty_confirmed",
                    independent_spec_violated=spec_name,
                    independent_input_idx=str(inp_idx),
                    independent_cuts=cuts_str,
                    independent_diff_fields=";".join(diffs),
                    mr_detector=_MR_EXPECTED_LABEL[spec_name],
                    fault_behavior=spec.description,
                    equivalence_or_fault_justification=(
                        f"Violated independent contract {spec_name} on input[{inp_idx}] cut(s)={cuts_str}; "
                        f"diverged fields: {','.join(diffs)}."
                    ),
                )
            )
        else:
            if not spec.is_equivalent_candidate:
                raise AssertionError(
                    f"Expected faulty mutant {spec.mutant_id} was NOT caught by independent oracle!"
                )
            # Stress-check equivalent candidates on fresh inputs.
            extra = find_independent_witness(
                spec.workflow,
                bf,
                sf,
                stress_by_wf[spec.workflow],
                norm_level=norm_level,
                clock_seed_base=base_seed + 19000,
            )
            if extra is not None:
                raise AssertionError(
                    f"Equivalent candidate {spec.mutant_id} failed {stress_inputs}-input stress check: {extra}"
                )
            confirmed_equivalent.append(spec.mutant_id)
            audit_rows.append(
                AuditRow(
                    mutant_id=spec.mutant_id,
                    operator_id=spec.operator_id,
                    workflow=spec.workflow,
                    fault_class=spec.fault_class,
                    origin_category=origin_cat,
                    source_reference=src_ref,
                    status="equivalent_confirmed",
                    independent_spec_violated="",
                    independent_input_idx="",
                    independent_cuts="",
                    independent_diff_fields="",
                    mr_detector="none",
                    fault_behavior=spec.description,
                    equivalence_or_fault_justification=EQUIVALENCE_JUSTIFICATIONS[spec.mutant_id],
                )
            )

    if len(confirmed_faulty) != 34 or set(confirmed_equivalent) != {"M02_A_eq", "M18_B_eq"}:
        raise AssertionError(
            f"Unexpected independent audit counts: faulty={len(confirmed_faulty)}, eq={confirmed_equivalent}"
        )

    if out_csv is not None:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(AUDIT_COLUMNS)
            for row in audit_rows:
                writer.writerow(row.to_row())

    return {
        "n_total": len(pool),
        "n_faulty": len(confirmed_faulty),
        "n_equivalent": len(confirmed_equivalent),
        "equivalent_ids": confirmed_equivalent,
        "rows": audit_rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run independent specification oracle audit on all 36 mutants.")
    parser.add_argument("--out", type=Path, default=Path("tables/mutants_independent_audit.csv"))
    parser.add_argument("--n-inputs", type=int, default=50)
    parser.add_argument("--stress-inputs", type=int, default=200)
    parser.add_argument("--base-seed", type=int, default=20261207)
    args = parser.parse_args()
    res = audit_all_mutants_independently(
        n_inputs=args.n_inputs,
        stress_inputs=args.stress_inputs,
        base_seed=args.base_seed,
        out_csv=args.out,
    )
    print(
        f"[INDEP-AUDIT] Golden A/B=0 violations; audited {res['n_total']} mutants -> "
        f"{res['n_faulty']} faulty confirmed, {res['n_equivalent']} equivalent confirmed "
        f"({', '.join(res['equivalent_ids'])}) -> {args.out}"
    )


if __name__ == "__main__":
    main()
