"""Deterministic stratified interruption schedule generator (S1) for E2/E3."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import random
from typing import Any, Sequence

from gen.cuts import CutPoint, get_valid_cuts

CANONICAL_CUT_CLASSES: tuple[str, ...] = ("start", "middle", "pre-effect", "post-commit")
_CANONICAL_MR_ORDER: tuple[str, ...] = ("MR1", "MR3", "MR4", "MR2", "MR5", "B2")


@dataclass(frozen=True)
class InterruptionSchedule:
    """Single deterministic test schedule binding an input, relation/oracle, and cut chain."""

    schedule_id: str
    strategy: str
    workflow_id: str
    input_idx: int
    input_data: dict[str, Any]
    mr_name: str
    cut_chain: tuple[int, ...]
    cut_class: str
    n_interrupts: int
    clock_seed: int


def _ordered_relations(active_mrs: Sequence[str]) -> list[str]:
    known = [mr for mr in _CANONICAL_MR_ORDER if mr in active_mrs]
    extra = [mr for mr in active_mrs if mr not in _CANONICAL_MR_ORDER]
    ordered = known + extra
    if not ordered:
        raise ValueError("active_mrs must contain at least one relation or oracle name")
    return ordered


def generate_s1_schedules(
    workflow_id: str,
    inputs: list[dict[str, Any]],
    budget: int,
    seed: int,
    active_mrs: Sequence[str] = ("MR1", "MR2", "MR3", "MR4", "MR5"),
) -> list[InterruptionSchedule]:
    """Enumerate schedules via stratified cut-class round-robin (S1) up to ``budget``."""
    if budget < 0:
        raise ValueError(f"budget must be >= 0, got {budget!r}")
    if budget == 0:
        return []
    if not inputs:
        raise ValueError("inputs must be non-empty when budget > 0")

    rng = random.Random(seed)
    ordered_mrs = _ordered_relations(active_mrs)
    schedules: list[InterruptionSchedule] = []
    mr2_counter = 0
    sweep = 0

    while len(schedules) < budget:
        for inp_idx, inp in enumerate(inputs):
            valid_cuts = get_valid_cuts(workflow_id, inp)
            cuts_by_class: dict[str, list[CutPoint]] = defaultdict(list)
            for cp in valid_cuts:
                cuts_by_class[cp.cut_class].append(cp)

            for mr_name in ordered_mrs:
                for cls_name in CANONICAL_CUT_CLASSES:
                    class_cuts = cuts_by_class.get(cls_name)
                    if not class_cuts:
                        continue

                    primary_cp = rng.choice(class_cuts)
                    clock_seed = rng.randint(1, 1_000_000)

                    if mr_name == "MR2":
                        other_cuts = [c for c in valid_cuts if c.cut_k != primary_cp.cut_k]
                        desired_len = 2 if (mr2_counter % 2 == 0) else 3
                        mr2_counter += 1
                        chain_len = min(desired_len, len(valid_cuts))
                        extra = rng.sample(other_cuts, k=chain_len - 1) if chain_len > 1 else []
                        chain_cps = sorted([primary_cp, *extra], key=lambda c: c.cut_k)
                        cut_chain = tuple(c.cut_k for c in chain_cps)
                        cut_class = "+".join(c.cut_class for c in chain_cps)
                        n_interrupts = len(cut_chain)
                    elif mr_name == "B2":
                        cut_chain = (primary_cp.cut_k,)
                        cut_class = primary_cp.cut_class
                        n_interrupts = 2
                    else:
                        cut_chain = (primary_cp.cut_k,)
                        cut_class = primary_cp.cut_class
                        n_interrupts = 1

                    schedules.append(
                        InterruptionSchedule(
                            schedule_id=f"s1_{workflow_id}_{mr_name.lower()}_s{sweep}_r{len(schedules):03d}_in{inp_idx}",
                            strategy="S1",
                            workflow_id=workflow_id,
                            input_idx=inp_idx,
                            input_data=inp,
                            mr_name=mr_name,
                            cut_chain=cut_chain,
                            cut_class=cut_class,
                            n_interrupts=n_interrupts,
                            clock_seed=clock_seed,
                        )
                    )
                    if len(schedules) >= budget:
                        return schedules
        sweep += 1

    return schedules


def generate_s2_schedules(
    workflow_id: str,
    inputs: list[dict[str, Any]],
    budget: int,
    seed: int,
    active_mrs: Sequence[str] = ("MR1", "MR2", "MR3", "MR4", "MR5"),
) -> list[InterruptionSchedule]:
    """Generate ``budget`` uniformly random-cut schedules (S2 / B3) with 1..3 interruptions."""
    if budget < 0:
        raise ValueError(f"budget must be >= 0, got {budget!r}")
    if budget == 0:
        return []
    if not inputs:
        raise ValueError("inputs must be non-empty when budget > 0")

    single_cut_mrs = [m for m in ("MR1", "MR3", "MR4", "MR5") if m in active_mrs]
    has_mr2 = "MR2" in active_mrs
    if not single_cut_mrs and not has_mr2:
        raise ValueError("active_mrs must contain at least one of MR1, MR2, MR3, MR4, MR5")

    rng = random.Random(seed)
    schedules: list[InterruptionSchedule] = []

    for r in range(budget):
        inp_idx = rng.randrange(len(inputs))
        inp = inputs[inp_idx]
        valid_cuts = get_valid_cuts(workflow_id, inp)
        if single_cut_mrs and has_mr2:
            n_int = rng.randint(1, 3)
        elif single_cut_mrs:
            n_int = 1
        else:
            n_int = rng.randint(2, 3)
        clock_seed = rng.randint(1, 1_000_000)

        if n_int == 1:
            cp = rng.choice(valid_cuts)
            mr_name = rng.choice(single_cut_mrs)
            cut_chain = (cp.cut_k,)
            cut_class = cp.cut_class
        else:
            mr_name = "MR2"
            chosen = sorted((rng.choice(valid_cuts) for _ in range(n_int)), key=lambda c: c.cut_k)
            cut_chain = tuple(c.cut_k for c in chosen)
            cut_class = "+".join(c.cut_class for c in chosen)

        schedules.append(
            InterruptionSchedule(
                schedule_id=f"s2_{workflow_id}_{mr_name.lower()}_sd{seed}_r{r:03d}_in{inp_idx}",
                strategy="S2",
                workflow_id=workflow_id,
                input_idx=inp_idx,
                input_data=inp,
                mr_name=mr_name,
                cut_chain=cut_chain,
                cut_class=cut_class,
                n_interrupts=n_int,
                clock_seed=clock_seed,
            )
        )

    return schedules
