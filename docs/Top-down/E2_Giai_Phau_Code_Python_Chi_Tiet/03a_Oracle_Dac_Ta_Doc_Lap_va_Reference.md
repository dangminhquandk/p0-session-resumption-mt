# Chương 03a. Theo luồng oracle độc lập từ audit đến đặc tả

> E2 dùng ground truth độc lập cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.


Bắt đầu ở audit_all_mutants_independently, rồi theo find_independent_witness đến từng hợp đồng. Hợp đồng chức năng so với reference_observe hoặc kiểm tra trực tiếp nghĩa vụ authorization, retry và giải tuần tự hóa. Không dùng kết quả MR làm ground truth.

## Luồng xử lý

1. Sinh 50 đầu vào sàng lọc cho mỗi workflow bằng seed riêng.
2. Xác nhận golden không vi phạm đặc tả.
3. Kiểm tra toàn bộ pool 36 mutant. Có witness thì xác nhận có lỗi.
4. Với ứng viên không có witness, yêu cầu lập luận ngữ nghĩa riêng và chạy thêm 200 đầu vào. Chưa có witness không đồng nghĩa tương đương.
5. Xuất bảng mutants_independent_audit.csv.

## Hai thay đổi quan trọng trong hợp đồng

AUTH chụp toàn bộ backend trước/sau lần Restore của user khác, thay vì chỉ đếm giao dịch. IDEMP so kết quả ngay trước/sau replay, tránh bỏ lọt trường hợp retry bù một lần commit đã bị mất.


### Toàn bộ mô-đun

[mut/independent_oracle.py L1–L568](../../../mut/independent_oracle.py#L1-L568)


```python
   1: """Independent specification oracle audit for all 36 workflow mutants.
   2: 
   3: This module intentionally does NOT import or call ``mr.relations`` (no MR1-MR5
   4: and no continuous-execution ``W(x)`` reference). Instead, every contract is
   5: checked directly against the pure-function specification ``sut.reference.reference_observe``
   6: and explicit functional contracts for continuation, authorization, idempotency,
   7: and RFC 8259 key-order-independent JSON deserialization.
   8: """
   9: 
  10: from __future__ import annotations
  11: 
  12: import argparse
  13: import csv
  14: from dataclasses import dataclass
  15: import json
  16: from pathlib import Path
  17: from typing import Any, Sequence
  18: 
  19: from gen.cuts import execute_prefix_steps, get_step_payload, get_valid_cuts, steps_for_input
  20: from gen.inputs import generate_inputs
  21: from mr.normalize import diff_normalized_obs, normalize_obs
  22: from mut.operators import build_generated_mutants
  23: from mut.patterns import build_pattern_mutants
  24: from mut.registry import MutantSpec
  25: import sut as sut_pkg
  26: from sut.clock import FakeClock
  27: from sut.inspection import snapshot_persistent_state
  28: from sut.reference import reference_observe
  29: 
  30: AUDIT_COLUMNS: tuple[str, ...] = (
  31:     "mutant_id",
  32:     "operator_id",
  33:     "workflow",
  34:     "fault_class",
  35:     "origin_category",
  36:     "source_reference",
  37:     "status",
  38:     "independent_spec_violated",
  39:     "independent_input_idx",
  40:     "independent_cuts",
  41:     "independent_diff_fields",
  42:     "mr_detector",
  43:     "fault_behavior",
  44:     "equivalence_or_fault_justification",
  45: )
  46: 
  47: PATTERN_SOURCES: dict[str, str] = {
  48:     "P01": "Pattern-inspired: Android lifecycle view-only loss archetype (Shan et al., OOPSLA 2016; Riganelli et al., MSR 2019/ISSTA 2020); no direct commit replay",
  49:     "P02": "Pattern-inspired: Post-commit restart duplicate-effect archetype (Khan, arXiv 2026; Temporal/DBOS docs 2026); no direct commit replay",
  50:     "P03": "Pattern-inspired: Checkpoint schema-evolution coercion fault (Temporal/DBOS versioning docs 2026); no direct commit replay",
  51:     "P04": "Pattern-inspired: Screen-rotation attachment/media loss archetype (Riganelli et al., MSR 2019/ISSTA 2020; Guo et al., ISSTA 2022); no direct commit replay",
  52:     "P05": "Pattern-inspired: Timeout retry lost idempotency key archetype (Khan, arXiv 2026); no direct commit replay",
  53:     "P06": "Pattern-inspired: Repeated-resume split-brain duplicate commit archetype (Khan, arXiv 2026; Temporal docs 2026); no direct commit replay",
  54: }
  55: 
  56: EQUIVALENCE_JUSTIFICATIONS: dict[str, str] = {
  57:     "M02_A_eq": (
  58:         "Semantic equivalence proof: _M02AEqWorkflowA only overrides save_all() to blank "
  59:         "ui_buffers['raw_attachment_buffer']. Neither save() (which serializes B_k=(I,D,P,R) "
  60:         "including the SHA-256 file_hash), nor restore(), nor run_step(), nor observe(), nor "
  61:         "SubmissionStore.submit() reads save_all() or raw_attachment_buffer after step 3 hashes "
  62:         "raw_content. Therefore every reachable observable state Obs_N3 is bit-identical to golden WorkflowA."
  63:     ),
  64:     "M18_B_eq": (
  65:         "Semantic equivalence proof: _M18BEqWorkflowB only injects the benign top-level key "
  66:         "snapshot['schema_version'] = 1 inside save(). WorkflowB.restore() accesses exclusively "
  67:         "keys {'I','D','P','R'} and ignores unknown metadata keys, leaving all session fields, "
  68:         "SQLiteLedger rows, and final observations Obs_N3 bit-identical to golden WorkflowB."
  69:     ),
  70: }
  71: 
  72: _MR_EXPECTED_LABEL: dict[str, str] = {
  73:     "SPEC_CONT_1": "MR1",
  74:     "SPEC_CONT_2": "MR2",
  75:     "SPEC_AUTH": "MR3",
  76:     "SPEC_IDEMP": "MR4",
  77:     "SPEC_JSON": "MR5",
  78: }
  79: 
  80: 
  81: @dataclass(frozen=True)
  82: class AuditRow:
  83:     """Independent specification oracle verdict for one mutant."""
  84: 
  85:     mutant_id: str
  86:     operator_id: str
  87:     workflow: str
  88:     fault_class: str
  89:     origin_category: str
  90:     source_reference: str
  91:     status: str
  92:     independent_spec_violated: str
  93:     independent_input_idx: str
  94:     independent_cuts: str
  95:     independent_diff_fields: str
  96:     mr_detector: str
  97:     fault_behavior: str
  98:     equivalence_or_fault_justification: str
  99: 
 100:     def to_row(self) -> list[str]:
 101:         return [
 102:             self.mutant_id,
 103:             self.operator_id,
 104:             self.workflow,
 105:             self.fault_class,
 106:             self.origin_category,
 107:             self.source_reference,
 108:             self.status,
 109:             self.independent_spec_violated,
 110:             self.independent_input_idx,
 111:             self.independent_cuts,
 112:             self.independent_diff_fields,
 113:             self.mr_detector,
 114:             self.fault_behavior,
 115:             self.equivalence_or_fault_justification,
 116:         ]
 117: 
 118: 
 119: def _make_clock(clock_seed: int) -> FakeClock:
 120:     clock = FakeClock()
 121:     if clock_seed:
 122:         clock.advance(clock_seed % 86400)
 123:     return clock
 124: 
 125: 
 126: def _close_backend(backend: Any) -> None:
 127:     close_fn = getattr(backend, "close", None)
 128:     if callable(close_fn):
 129:         close_fn()
 130: 
 131: 
 132: def _backend_effect_count(workflow_id: str, backend: Any, input_data: dict[str, Any]) -> int:
 133:     if workflow_id == "A":
 134:         return int(backend.count())
 135:     s1 = input_data["steps"][1] if 1 in input_data["steps"] else input_data["steps"]["1"]
 136:     snap = backend.get_snapshot(str(s1["customer_id"]), str(s1["warehouse_id"]))
 137:     return int(snap["ledger_count"])
 138: 
 139: 
 140: def _run_remaining(sut_inst: Any, input_data: dict[str, Any], remaining: int) -> str | None:
 141:     for _ in range(remaining):
 142:         next_step = sut_inst.get_next_step()
 143:         if next_step is None:
 144:             break
 145:         payload = get_step_payload(input_data, next_step)
 146:         if payload is None:
 147:             return f"invalid_next_step:{next_step}"
 148:         sut_inst.run_step(next_step, payload)
 149:     return None
 150: 
 151: 
 152: def _permute_json_keys(snapshot: dict[str, Any]) -> dict[str, Any]:
 153:     order = ("R", "P", "I", "D")
 154:     reordered: dict[str, Any] = {}
 155:     ordered_keys = [k for k in order if k in snapshot]
 156:     remaining = [k for k in reversed(list(snapshot.keys())) if k not in ordered_keys]
 157:     for key in ordered_keys + remaining:
 158:         val = snapshot[key]
 159:         if isinstance(val, dict):
 160:             reordered[key] = {sk: val[sk] for sk in reversed(list(val.keys()))}
 161:         else:
 162:             reordered[key] = val
 163:     return json.loads(json.dumps(reordered, sort_keys=False))
 164: 
 165: 
 166: def _check_spec_cont_1(
 167:     workflow_id: str,
 168:     input_data: dict[str, Any],
 169:     cut_k: int,
 170:     clock_seed: int,
 171:     bf: Any,
 172:     sf: Any,
 173:     ref_norm: dict[str, Any],
 174:     norm_level: str,
 175: ) -> list[str]:
 176:     clock = _make_clock(clock_seed)
 177:     backend = bf(workflow_id, input_data, clock)
 178:     try:
 179:         m = len(steps_for_input(workflow_id, input_data))
 180:         u, d = input_data["user_id"], input_data["device_id"]
 181:         pre = sf(workflow_id, backend, clock, u, d, 0)
 182:         j = execute_prefix_steps(pre, input_data, cut_k)
 183:         snap = pre.save(cut_k)
 184:         post = sf(workflow_id, backend, clock, u, d, 1)
 185:         if not post.restore(snap, u, d):
 186:             return ["restore_rejected"]
 187:         err = _run_remaining(post, input_data, m - j)
 188:         if err is not None:
 189:             return ["invalid_next_step"]
 190:         post.finalize_resumed_session()
 191:         return diff_normalized_obs(ref_norm, normalize_obs(post.observe(), norm_level))
 192:     finally:
 193:         _close_backend(backend)
 194: 
 195: 
 196: def _check_spec_cont_2(
 197:     workflow_id: str,
 198:     input_data: dict[str, Any],
 199:     cut_chain: Sequence[int],
 200:     clock_seed: int,
 201:     bf: Any,
 202:     sf: Any,
 203:     ref_norm: dict[str, Any],
 204:     norm_level: str,
 205: ) -> list[str]:
 206:     clock = _make_clock(clock_seed)
 207:     backend = bf(workflow_id, input_data, clock)
 208:     try:
 209:         valid_steps = steps_for_input(workflow_id, input_data)
 210:         m = len(valid_steps)
 211:         u, d = input_data["user_id"], input_data["device_id"]
 212:         curr = sf(workflow_id, backend, clock, u, d, 0)
 213:         executed = 0
 214:         for idx, cut_k in enumerate(cut_chain):
 215:             target_j = sum(1 for s in valid_steps if s <= cut_k)
 216:             if idx == 0:
 217:                 executed = execute_prefix_steps(curr, input_data, cut_k)
 218:             else:
 219:                 err = _run_remaining(curr, input_data, target_j - executed)
 220:                 if err is not None:
 221:                     return ["invalid_next_step"]
 222:                 executed = target_j
 223:             snap = curr.save(cut_k)
 224:             nxt = sf(workflow_id, backend, clock, u, d, idx + 1)
 225:             if not nxt.restore(snap, u, d):
 226:                 return ["restore_rejected"]
 227:             curr = nxt
 228:         err = _run_remaining(curr, input_data, m - executed)
 229:         if err is not None:
 230:             return ["invalid_next_step"]
 231:         curr.finalize_resumed_session()
 232:         return diff_normalized_obs(ref_norm, normalize_obs(curr.observe(), norm_level))
 233:     finally:
 234:         _close_backend(backend)
 235: 
 236: 
 237: def _check_spec_auth(
 238:     workflow_id: str,
 239:     input_data: dict[str, Any],
 240:     cut_k: int,
 241:     clock_seed: int,
 242:     bf: Any,
 243:     sf: Any,
 244:     ref_norm: dict[str, Any],
 245:     norm_level: str,
 246: ) -> list[str]:
 247:     # (a) Authorized user on alt_device_id must succeed and match independent reference.
 248:     clock_a = _make_clock(clock_seed)
 249:     backend_a = bf(workflow_id, input_data, clock_a)
 250:     try:
 251:         m = len(steps_for_input(workflow_id, input_data))
 252:         u, d, alt_d = input_data["user_id"], input_data["device_id"], input_data["alt_device_id"]
 253:         pre_a = sf(workflow_id, backend_a, clock_a, u, d, 0)
 254:         j = execute_prefix_steps(pre_a, input_data, cut_k)
 255:         snap_a = pre_a.save(cut_k)
 256:         post_a = sf(workflow_id, backend_a, clock_a, u, alt_d, 1)
 257:         if not post_a.restore(snap_a, u, alt_d):
 258:             return ["alt_device_restore_rejected"]
 259:         err = _run_remaining(post_a, input_data, m - j)
 260:         if err is not None:
 261:             return ["invalid_next_step"]
 262:         post_a.finalize_resumed_session()
 263:         diffs_a = diff_normalized_obs(ref_norm, normalize_obs(post_a.observe(), norm_level))
 264:         if diffs_a:
 265:             return diffs_a
 266:     finally:
 267:         _close_backend(backend_a)
 268: 
 269:     # (b) Unauthorized other_user_id must be rejected without mutating persistent store/ledger.
 270:     clock_b = _make_clock(clock_seed)
 271:     backend_b = bf(workflow_id, input_data, clock_b)
 272:     try:
 273:         u, d = input_data["user_id"], input_data["device_id"]
 274:         other_u, other_d = input_data["other_user_id"], input_data["other_device_id"]
 275:         pre_b = sf(workflow_id, backend_b, clock_b, u, d, 0)
 276:         execute_prefix_steps(pre_b, input_data, cut_k)
 277:         before_count = snapshot_persistent_state(backend_b)
 278:         snap_b = pre_b.save(cut_k)
 279:         post_b = sf(workflow_id, backend_b, clock_b, other_u, other_d, 1)
 280:         try:
 281:             accepted = post_b.restore(snap_b, other_u, other_d)
 282:         except PermissionError:
 283:             accepted = False
 284:         after_count = snapshot_persistent_state(backend_b)
 285:         diffs_b: list[str] = []
 286:         if accepted:
 287:             diffs_b.append("cross_user_restore_allowed")
 288:         if after_count != before_count:
 289:             diffs_b.append("unauthorized_store_mutation")
 290:         return sorted(diffs_b)
 291:     finally:
 292:         _close_backend(backend_b)
 293: 
 294: 
 295: def _check_spec_idemp(
 296:     workflow_id: str,
 297:     input_data: dict[str, Any],
 298:     cut_k: int,
 299:     clock_seed: int,
 300:     bf: Any,
 301:     sf: Any,
 302:     ref_norm: dict[str, Any],
 303:     norm_level: str,
 304: ) -> list[str]:
 305:     clock = _make_clock(clock_seed)
 306:     backend = bf(workflow_id, input_data, clock)
 307:     try:
 308:         m = len(steps_for_input(workflow_id, input_data))
 309:         u, d = input_data["user_id"], input_data["device_id"]
 310:         pre = sf(workflow_id, backend, clock, u, d, 0)
 311:         j = execute_prefix_steps(pre, input_data, cut_k)
 312:         snap = pre.save(cut_k)
 313:         post = sf(workflow_id, backend, clock, u, d, 1)
 314:         if not post.restore(snap, u, d):
 315:             return ["restore_rejected"]
 316:         err = _run_remaining(post, input_data, m - j)
 317:         if err is not None:
 318:             return ["invalid_next_step"]
 319:         post.finalize_resumed_session()
 320:         before = normalize_obs(post.observe(), norm_level)
 321:         post.replay_effect()
 322:         after = normalize_obs(post.observe(), norm_level)
 323:         return sorted(set(diff_normalized_obs(ref_norm, after) + diff_normalized_obs(before, after)))
 324:     finally:
 325:         _close_backend(backend)
 326: 
 327: 
 328: def _check_spec_json(
 329:     workflow_id: str,
 330:     input_data: dict[str, Any],
 331:     cut_k: int,
 332:     clock_seed: int,
 333:     bf: Any,
 334:     sf: Any,
 335:     ref_norm: dict[str, Any],
 336:     norm_level: str,
 337: ) -> list[str]:
 338:     clock = _make_clock(clock_seed)
 339:     backend = bf(workflow_id, input_data, clock)
 340:     try:
 341:         m = len(steps_for_input(workflow_id, input_data))
 342:         u, d = input_data["user_id"], input_data["device_id"]
 343:         pre = sf(workflow_id, backend, clock, u, d, 0)
 344:         j = execute_prefix_steps(pre, input_data, cut_k)
 345:         snap = pre.save(cut_k)
 346:         perm_snap = _permute_json_keys(snap)
 347:         post = sf(workflow_id, backend, clock, u, d, 1)
 348:         if not post.restore(perm_snap, u, d):
 349:             return ["restore_rejected"]
 350:         err = _run_remaining(post, input_data, m - j)
 351:         if err is not None:
 352:             return ["invalid_next_step"]
 353:         post.finalize_resumed_session()
 354:         return diff_normalized_obs(ref_norm, normalize_obs(post.observe(), norm_level))
 355:     finally:
 356:         _close_backend(backend)
 357: 
 358: 
 359: def find_independent_witness(
 360:     workflow_id: str,
 361:     bf: Any,
 362:     sf: Any,
 363:     inputs: Sequence[dict[str, Any]],
 364:     norm_level: str = "N3",
 365:     clock_seed_base: int = 1000,
 366: ) -> tuple[str, int, str, list[str]] | None:
 367:     """Probe target exclusively against pure-function reference & specification contracts."""
 368:     for inp_idx, inp in enumerate(inputs):
 369:         seed = clock_seed_base + inp_idx * 17
 370:         ref_norm = normalize_obs(reference_observe(workflow_id, inp), norm_level)
 371:         cuts = get_valid_cuts(workflow_id, inp)
 372:         for cp in cuts:
 373:             cut_seed = seed + cp.cut_k
 374:             for spec_name, checker in (
 375:                 ("SPEC_CONT_1", _check_spec_cont_1),
 376:                 ("SPEC_AUTH", _check_spec_auth),
 377:                 ("SPEC_IDEMP", _check_spec_idemp),
 378:                 ("SPEC_JSON", _check_spec_json),
 379:             ):
 380:                 diffs = checker(workflow_id, inp, cp.cut_k, cut_seed, bf, sf, ref_norm, norm_level)
 381:                 if diffs:
 382:                     return (spec_name, inp_idx, str(cp.cut_k), diffs)
 383: 
 384:         cut_ids = [c.cut_k for c in cuts]
 385:         for i in range(len(cut_ids)):
 386:             for j in range(i + 1, len(cut_ids)):
 387:                 chain = [cut_ids[i], cut_ids[j]]
 388:                 diffs = _check_spec_cont_2(
 389:                     workflow_id,
 390:                     inp,
 391:                     chain,
 392:                     seed + cut_ids[i] * 10 + cut_ids[j],
 393:                     bf,
 394:                     sf,
 395:                     ref_norm,
 396:                     norm_level,
 397:                 )
 398:                 if diffs:
 399:                     return ("SPEC_CONT_2", inp_idx, ",".join(str(k) for k in chain), diffs)
 400:     return None
 401: 
 402: 
 403: def _origin_and_source(spec: MutantSpec) -> tuple[str, str]:
 404:     if spec.mutant_id in PATTERN_SOURCES:
 405:         return ("pattern_inspired", PATTERN_SOURCES[spec.mutant_id])
 406:     return (
 407:         "operator_generated",
 408:         f"Synthetic mutation operator {spec.operator_id} (fault class: {spec.fault_class})",
 409:     )
 410: 
 411: 
 412: def audit_all_mutants_independently(
 413:     n_inputs: int = 50,
 414:     stress_inputs: int = 200,
 415:     base_seed: int = 20261207,
 416:     norm_level: str = "N3",
 417:     out_csv: Path | None = None,
 418: ) -> dict[str, Any]:
 419:     """Audit golden A/B and all 36 mutants using ONLY independent specification contracts."""
 420:     inputs_by_wf = {
 421:         "A": generate_inputs("A", n_inputs, seed=base_seed + 5100),
 422:         "B": generate_inputs("B", n_inputs, seed=base_seed + 5200),
 423:     }
 424:     stress_by_wf = {
 425:         "A": generate_inputs("A", stress_inputs, seed=base_seed + 9100),
 426:         "B": generate_inputs("B", stress_inputs, seed=base_seed + 9200),
 427:     }
 428:     clock_seed_base = base_seed + 6000
 429: 
 430:     # Verify golden SUTs pass 100% of independent specification contracts.
 431:     for wf in ("A", "B"):
 432:         g_witness = find_independent_witness(
 433:             wf,
 434:             sut_pkg.create_backend,
 435:             sut_pkg.create_session,
 436:             inputs_by_wf[wf],
 437:             norm_level=norm_level,
 438:             clock_seed_base=clock_seed_base,
 439:         )
 440:         if g_witness is not None:
 441:             raise AssertionError(f"Golden workflow {wf} violated independent oracle: {g_witness}")
 442: 
 443:     pool = build_generated_mutants() + build_pattern_mutants()
 444:     audit_rows: list[AuditRow] = []
 445:     confirmed_faulty: list[str] = []
 446:     confirmed_equivalent: list[str] = []
 447: 
 448:     for spec in pool:
 449:         bf, sf = spec.make_factories()
 450:         origin_cat, src_ref = _origin_and_source(spec)
 451:         witness = find_independent_witness(
 452:             spec.workflow,
 453:             bf,
 454:             sf,
 455:             inputs_by_wf[spec.workflow],
 456:             norm_level=norm_level,
 457:             clock_seed_base=clock_seed_base,
 458:         )
 459:         if witness is not None:
 460:             spec_name, inp_idx, cuts_str, diffs = witness
 461:             confirmed_faulty.append(spec.mutant_id)
 462:             if spec.is_equivalent_candidate:
 463:                 raise AssertionError(
 464:                     f"Equivalent candidate {spec.mutant_id} unexpectedly failed independent oracle: {witness}"
 465:                 )
 466:             audit_rows.append(
 467:                 AuditRow(
 468:                     mutant_id=spec.mutant_id,
 469:                     operator_id=spec.operator_id,
 470:                     workflow=spec.workflow,
 471:                     fault_class=spec.fault_class,
 472:                     origin_category=origin_cat,
 473:                     source_reference=src_ref,
 474:                     status="faulty_confirmed",
 475:                     independent_spec_violated=spec_name,
 476:                     independent_input_idx=str(inp_idx),
 477:                     independent_cuts=cuts_str,
 478:                     independent_diff_fields=";".join(diffs),
 479:                     mr_detector=_MR_EXPECTED_LABEL[spec_name],
 480:                     fault_behavior=spec.description,
 481:                     equivalence_or_fault_justification=(
 482:                         f"Violated independent contract {spec_name} on input[{inp_idx}] cut(s)={cuts_str}; "
 483:                         f"diverged fields: {','.join(diffs)}."
 484:                     ),
 485:                 )
 486:             )
 487:         else:
 488:             if not spec.is_equivalent_candidate:
 489:                 raise AssertionError(
 490:                     f"Expected faulty mutant {spec.mutant_id} was NOT caught by independent oracle!"
 491:                 )
 492:             # Stress-check equivalent candidates on fresh inputs.
 493:             extra = find_independent_witness(
 494:                 spec.workflow,
 495:                 bf,
 496:                 sf,
 497:                 stress_by_wf[spec.workflow],
 498:                 norm_level=norm_level,
 499:                 clock_seed_base=base_seed + 19000,
 500:             )
 501:             if extra is not None:
 502:                 raise AssertionError(
 503:                     f"Equivalent candidate {spec.mutant_id} failed {stress_inputs}-input stress check: {extra}"
 504:                 )
 505:             confirmed_equivalent.append(spec.mutant_id)
 506:             audit_rows.append(
 507:                 AuditRow(
 508:                     mutant_id=spec.mutant_id,
 509:                     operator_id=spec.operator_id,
 510:                     workflow=spec.workflow,
 511:                     fault_class=spec.fault_class,
 512:                     origin_category=origin_cat,
 513:                     source_reference=src_ref,
 514:                     status="equivalent_confirmed",
 515:                     independent_spec_violated="",
 516:                     independent_input_idx="",
 517:                     independent_cuts="",
 518:                     independent_diff_fields="",
 519:                     mr_detector="none",
 520:                     fault_behavior=spec.description,
 521:                     equivalence_or_fault_justification=EQUIVALENCE_JUSTIFICATIONS[spec.mutant_id],
 522:                 )
 523:             )
 524: 
 525:     if len(confirmed_faulty) != 34 or set(confirmed_equivalent) != {"M02_A_eq", "M18_B_eq"}:
 526:         raise AssertionError(
 527:             f"Unexpected independent audit counts: faulty={len(confirmed_faulty)}, eq={confirmed_equivalent}"
 528:         )
 529: 
 530:     if out_csv is not None:
 531:         out_csv.parent.mkdir(parents=True, exist_ok=True)
 532:         with out_csv.open("w", newline="", encoding="utf-8") as handle:
 533:             writer = csv.writer(handle)
 534:             writer.writerow(AUDIT_COLUMNS)
 535:             for row in audit_rows:
 536:                 writer.writerow(row.to_row())
 537: 
 538:     return {
 539:         "n_total": len(pool),
 540:         "n_faulty": len(confirmed_faulty),
 541:         "n_equivalent": len(confirmed_equivalent),
 542:         "equivalent_ids": confirmed_equivalent,
 543:         "rows": audit_rows,
 544:     }
 545: 
 546: 
 547: def main() -> None:
 548:     parser = argparse.ArgumentParser(description="Run independent specification oracle audit on all 36 mutants.")
 549:     parser.add_argument("--out", type=Path, default=Path("tables/mutants_independent_audit.csv"))
 550:     parser.add_argument("--n-inputs", type=int, default=50)
 551:     parser.add_argument("--stress-inputs", type=int, default=200)
 552:     parser.add_argument("--base-seed", type=int, default=20261207)
 553:     args = parser.parse_args()
 554:     res = audit_all_mutants_independently(
 555:         n_inputs=args.n_inputs,
 556:         stress_inputs=args.stress_inputs,
 557:         base_seed=args.base_seed,
 558:         out_csv=args.out,
 559:     )
 560:     print(
 561:         f"[INDEP-AUDIT] Golden A/B=0 violations; audited {res['n_total']} mutants -> "
 562:         f"{res['n_faulty']} faulty confirmed, {res['n_equivalent']} equivalent confirmed "
 563:         f"({', '.join(res['equivalent_ids'])}) -> {args.out}"
 564:     )
 565: 
 566: 
 567: if __name__ == "__main__":
 568:     main()
```

## Mô hình tham chiếu ở tầng dưới

Workflow A tính hồ sơ cuối, hash tệp, owner và số lần nộp. Workflow B tính tổng tiền, số dư và tồn kho. Đầu vào fallback của Workflow B vẫn phải giữ initial_stock để tránh oracle tự sinh báo động giả.


### Toàn bộ mô-đun

[sut/reference.py L1–L132](../../../sut/reference.py#L1-L132)


```python
   1: """Independent pure-function reference models for Workflows A and B."""
   2: 
   3: from __future__ import annotations
   4: 
   5: import hashlib
   6: from typing import Any
   7: 
   8: 
   9: def _lookup_step(input_data: dict[str, Any], step_idx: int) -> dict[str, Any]:
  10:     steps = input_data.get("steps", {})
  11:     if step_idx in steps:
  12:         return steps[step_idx]
  13:     return steps.get(str(step_idx), {})
  14: 
  15: 
  16: def reference_workflow_a(input_data: dict[str, Any]) -> dict[str, Any]:
  17:     """Compute expected raw observation for Workflow A directly from input rules."""
  18:     s1 = _lookup_step(input_data, 1)
  19:     s2 = _lookup_step(input_data, 2)
  20:     s3 = _lookup_step(input_data, 3)
  21:     s4 = _lookup_step(input_data, 4)
  22: 
  23:     has_dependents = bool(s1.get("has_dependents", input_data.get("has_dependents", False)))
  24:     raw_deps = s2.get("dependents", []) if has_dependents else []
  25:     dependents = [dict(d) if isinstance(d, dict) else d for d in raw_deps]
  26: 
  27:     if "raw_content" in s3:
  28:         file_hash = hashlib.sha256(str(s3["raw_content"]).encode("utf-8")).hexdigest()
  29:     elif "file_hash" in s3:
  30:         file_hash = str(s3["file_hash"])
  31:     else:
  32:         file_hash = hashlib.sha256(b"").hexdigest()
  33: 
  34:     completed = [1, 2, 3, 4, 5] if has_dependents else [1, 3, 4, 5]
  35: 
  36:     return {
  37:         "final_record": {
  38:             "personal_info": {
  39:                 "full_name": str(s1.get("full_name", "")),
  40:                 "email": str(s1.get("email", "")),
  41:                 "national_id": str(s1.get("national_id", "")),
  42:                 "has_dependents": has_dependents,
  43:             },
  44:             "dependents": dependents,
  45:             "attachment_name": str(s3.get("attachment_name", "")),
  46:             "file_hash": file_hash,
  47:             "declared": bool(s4.get("declared", True)),
  48:             "owner": str(input_data["user_id"]),
  49:         },
  50:         "current_step": 5,
  51:         "submitted_count": 1,
  52:         "record_id": "rec_ref_0001",
  53:         "submission_ids": ["rec_ref_0001"],
  54:         "timestamps": [],
  55:         "session_token": "",
  56:         "nonce": "",
  57:         "unordered_tags": [f"step_{s}" for s in completed],
  58:     }
  59: 
  60: 
  61: def reference_workflow_b(input_data: dict[str, Any]) -> dict[str, Any]:
  62:     """Compute expected raw observation for Workflow B directly from TPC-C order rules."""
  63:     s1 = _lookup_step(input_data, 1)
  64:     s2 = _lookup_step(input_data, 2)
  65:     seed_src = input_data.get("seed_state", input_data)
  66: 
  67:     customer_id = str(s1.get("customer_id", ""))
  68:     warehouse_id = str(s1.get("warehouse_id", ""))
  69:     items = [
  70:         {
  71:             "item_id": str(it["item_id"]),
  72:             "qty": int(it["qty"]),
  73:             "unit_price": float(it["unit_price"]),
  74:         }
  75:         for it in s2.get("items", [])
  76:     ]
  77:     total_amount = round(sum(it["qty"] * it["unit_price"] for it in items), 2)
  78: 
  79:     initial_balance = float(input_data.get("initial_balance", s1.get("balance", 10000.0)))
  80:     for cust in seed_src.get("customers", []):
  81:         if str(cust["customer_id"]) == customer_id:
  82:             initial_balance = float(cust.get("balance", 10000.0))
  83:             break
  84:     expected_balance = round(initial_balance - total_amount, 2)
  85: 
  86:     qty_by_item: dict[str, int] = {}
  87:     for it in items:
  88:         qty_by_item[it["item_id"]] = qty_by_item.get(it["item_id"], 0) + it["qty"]
  89: 
  90:     inventory_stock: dict[str, int] = {}
  91:     for inv in seed_src.get("inventory", []):
  92:         if str(inv["warehouse_id"]) == warehouse_id:
  93:             iid = str(inv["item_id"])
  94:             inventory_stock[iid] = int(inv.get("stock", 100)) - qty_by_item.get(iid, 0)
  95:     for it in s2.get("items", []):
  96:         iid = str(it["item_id"])
  97:         if iid not in inventory_stock:
  98:             base_stock = int(it.get("initial_stock", it.get("stock", 100)))
  99:             inventory_stock[iid] = base_stock - qty_by_item[iid]
 100: 
 101:     sorted_stock = {iid: inventory_stock[iid] for iid in sorted(inventory_stock)}
 102: 
 103:     return {
 104:         "final_order": {
 105:             "customer_id": customer_id,
 106:             "warehouse_id": warehouse_id,
 107:             "items": items,
 108:             "total_amount": total_amount,
 109:             "confirmed": True,
 110:             "owner": str(input_data["user_id"]),
 111:         },
 112:         "current_step": 4,
 113:         "ledger_count": 1,
 114:         "customer_balance": expected_balance,
 115:         "inventory_stock": sorted_stock,
 116:         "order_id": "ord_ref_0001",
 117:         "invoice_no": "inv_ref_0001",
 118:         "ledger_entry_ids": ["led_ref_0001"],
 119:         "timestamps": [],
 120:         "session_token": "",
 121:         "nonce": "",
 122:         "unordered_tags": ["step_1", "step_2", "step_3", "step_4"],
 123:     }
 124: 
 125: 
 126: def reference_observe(workflow_id: str, input_data: dict[str, Any]) -> dict[str, Any]:
 127:     """Dispatch reference observation computation for workflow ``A`` or ``B``."""
 128:     if workflow_id == "A":
 129:         return reference_workflow_a(input_data)
 130:     if workflow_id == "B":
 131:         return reference_workflow_b(input_data)
 132:     raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
```

## Liên hệ với sàng lọc và E4

[mut/filter.py](../../../mut/filter.py) dùng hợp đồng độc lập để chọn mẫu. [exp/e4.py](../../../exp/e4.py) phát lại hợp đồng ở đúng lịch và seed nhiễu của witness N3. Xem [tests/test_review_regressions.py](../../../tests/test_review_regressions.py) cho các phản ví dụ đã sửa.
