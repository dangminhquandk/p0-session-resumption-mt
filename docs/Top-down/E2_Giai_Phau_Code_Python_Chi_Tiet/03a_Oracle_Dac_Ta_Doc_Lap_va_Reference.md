# Chương 03a. Theo luồng oracle độc lập từ audit đến đặc tả

## Đồng bộ theo code `426dbca`

Trước chuẩn hóa, [`sut/inspection.py`](../../../sut/inspection.py) chụp trạng thái bền vững và kiểm tra hai chiều order–ledger, chủ thể, số tiền, trạng thái xác nhận và tham chiếu ID. ID sai kiểu và danh sách ID null được trả thành diff. [`mr/normalize.py`](../../../mr/normalize.py) giữ ID sai kiểu để comparator JSON phân biệt boolean với số. N3 vẫn gán nhãn ID trong từng quan sát sau lớp kiểm tra này.

MR3 thử user khác trên ba thiết bị original/alt/other và so backend trước/sau. MR4 và hợp đồng IDEMP gọi hai `replay_effect()` liên tiếp rồi so trạng thái trước/sau với tham chiếu. Các checker kiểm tra kết thúc workflow. [`mut/independent_oracle.py`](../../../mut/independent_oracle.py) duyệt cả chuỗi hai và ba cut phân biệt. Oracle dùng đặc tả riêng và cùng một số helper chuẩn hóa/kiểm tra bền vững với MR.

E2 dùng Exact McNemar theo cặp mutant, RTK chưa phát hiện nhận điểm phạt 301. E3 lấy trung bình theo seed cho từng mutant rồi ghép 34 cặp để kiểm định. Wilcoxon dùng SciPy `method="auto"`, A12 so mọi cặp chéo hai mẫu, bootstrap 5.000 lần lấy mẫu lại mutant. Holm hiệu chỉnh riêng từng họ chỉ số. Tỷ lệ, AUC và RTK được giữ nguyên độ chính xác đến lúc xuất bảng. Pipeline E3 ghi hai golden S2 ở seed đầu, tương ứng hai workflow; các dòng mutant qua 30 seed là đơn vị đánh giá khác với golden.

Các số liệu trong bảng được đối chiếu với CSV hiện hành. Các đoạn mã có liên kết khoảng dòng được cập nhật theo nguồn hiện tại.

> E2 dùng ground truth từ oracle đặc tả cài riêng cho 36 mutant, giữ 34 có lỗi và loại hai trường hợp có lập luận tương đương. Năm cấu hình chính là MR, B1, B2, B4 và B5, cộng bốn cấu hình ablation. Log có 316 dòng. Kill rate dùng Exact McNemar ghép cặp. RTK chưa phát hiện dùng điểm phạt 301, được gọi rõ là runs_to_kill_penalized.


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

[mut/independent_oracle.py L1–L603](../../../mut/independent_oracle.py#L1-L603)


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
  27: from sut.inspection import check_persistent_invariants, snapshot_persistent_state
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
 190:         term_diffs = ["workflow_not_terminated"] if post.get_next_step() is not None else []
 191:         post.finalize_resumed_session()
 192:         obs = post.observe()
 193:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs)
 194:         return sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs, norm_level)) + inv_diffs + term_diffs))
 195:     finally:
 196:         _close_backend(backend)
 197:
 198:
 199: def _check_spec_cont_2(
 200:     workflow_id: str,
 201:     input_data: dict[str, Any],
 202:     cut_chain: Sequence[int],
 203:     clock_seed: int,
 204:     bf: Any,
 205:     sf: Any,
 206:     ref_norm: dict[str, Any],
 207:     norm_level: str,
 208: ) -> list[str]:
 209:     clock = _make_clock(clock_seed)
 210:     backend = bf(workflow_id, input_data, clock)
 211:     try:
 212:         valid_steps = steps_for_input(workflow_id, input_data)
 213:         m = len(valid_steps)
 214:         u, d = input_data["user_id"], input_data["device_id"]
 215:         curr = sf(workflow_id, backend, clock, u, d, 0)
 216:         executed = 0
 217:         for idx, cut_k in enumerate(cut_chain):
 218:             target_j = sum(1 for s in valid_steps if s <= cut_k)
 219:             if idx == 0:
 220:                 executed = execute_prefix_steps(curr, input_data, cut_k)
 221:             else:
 222:                 err = _run_remaining(curr, input_data, target_j - executed)
 223:                 if err is not None:
 224:                     return ["invalid_next_step"]
 225:                 executed = target_j
 226:             snap = curr.save(cut_k)
 227:             nxt = sf(workflow_id, backend, clock, u, d, idx + 1)
 228:             if not nxt.restore(snap, u, d):
 229:                 return ["restore_rejected"]
 230:             curr = nxt
 231:         err = _run_remaining(curr, input_data, m - executed)
 232:         if err is not None:
 233:             return ["invalid_next_step"]
 234:         term_diffs = ["workflow_not_terminated"] if curr.get_next_step() is not None else []
 235:         curr.finalize_resumed_session()
 236:         obs = curr.observe()
 237:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs)
 238:         return sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs, norm_level)) + inv_diffs + term_diffs))
 239:     finally:
 240:         _close_backend(backend)
 241:
 242:
 243: def _check_spec_auth(
 244:     workflow_id: str,
 245:     input_data: dict[str, Any],
 246:     cut_k: int,
 247:     clock_seed: int,
 248:     bf: Any,
 249:     sf: Any,
 250:     ref_norm: dict[str, Any],
 251:     norm_level: str,
 252: ) -> list[str]:
 253:     # (a) Authorized user on alt_device_id must succeed and match independent reference.
 254:     clock_a = _make_clock(clock_seed)
 255:     backend_a = bf(workflow_id, input_data, clock_a)
 256:     try:
 257:         m = len(steps_for_input(workflow_id, input_data))
 258:         u, d, alt_d = input_data["user_id"], input_data["device_id"], input_data["alt_device_id"]
 259:         pre_a = sf(workflow_id, backend_a, clock_a, u, d, 0)
 260:         j = execute_prefix_steps(pre_a, input_data, cut_k)
 261:         snap_a = pre_a.save(cut_k)
 262:         post_a = sf(workflow_id, backend_a, clock_a, u, alt_d, 1)
 263:         if not post_a.restore(snap_a, u, alt_d):
 264:             return ["alt_device_restore_rejected"]
 265:         err = _run_remaining(post_a, input_data, m - j)
 266:         if err is not None:
 267:             return ["invalid_next_step"]
 268:         term_diffs = ["workflow_not_terminated"] if post_a.get_next_step() is not None else []
 269:         post_a.finalize_resumed_session()
 270:         obs_a = post_a.observe()
 271:         inv_diffs_a = check_persistent_invariants(workflow_id, backend_a, obs_a)
 272:         diffs_a = sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs_a, norm_level)) + inv_diffs_a + term_diffs))
 273:         if diffs_a:
 274:             return diffs_a
 275:     finally:
 276:         _close_backend(backend_a)
 277:
 278:     # (b) Unauthorized other_user_id must be rejected on both original and other device without mutating persistent state.
 279:     clock_b = _make_clock(clock_seed)
 280:     backend_b = bf(workflow_id, input_data, clock_b)
 281:     try:
 282:         u, d = input_data["user_id"], input_data["device_id"]
 283:         other_u, other_d = input_data["other_user_id"], input_data["other_device_id"]
 284:         pre_b = sf(workflow_id, backend_b, clock_b, u, d, 0)
 285:         execute_prefix_steps(pre_b, input_data, cut_k)
 286:         snap_b = pre_b.save(cut_k)
 287:         for attempt_idx, attempt_device in enumerate((d, input_data["alt_device_id"], other_d), start=1):
 288:             before_state = snapshot_persistent_state(backend_b)
 289:             post_b = sf(workflow_id, backend_b, clock_b, other_u, attempt_device, attempt_idx)
 290:             try:
 291:                 accepted = post_b.restore(snap_b, other_u, attempt_device)
 292:             except PermissionError:
 293:                 accepted = False
 294:             after_state = snapshot_persistent_state(backend_b)
 295:             diffs_b: list[str] = []
 296:             if accepted:
 297:                 diffs_b.append("cross_user_restore_allowed")
 298:             if after_state != before_state:
 299:                 diffs_b.append("unauthorized_store_mutation")
 300:             if diffs_b:
 301:                 return sorted(diffs_b)
 302:         return []
 303:     finally:
 304:         _close_backend(backend_b)
 305:
 306:
 307: def _check_spec_idemp(
 308:     workflow_id: str,
 309:     input_data: dict[str, Any],
 310:     cut_k: int,
 311:     clock_seed: int,
 312:     bf: Any,
 313:     sf: Any,
 314:     ref_norm: dict[str, Any],
 315:     norm_level: str,
 316: ) -> list[str]:
 317:     clock = _make_clock(clock_seed)
 318:     backend = bf(workflow_id, input_data, clock)
 319:     try:
 320:         m = len(steps_for_input(workflow_id, input_data))
 321:         u, d = input_data["user_id"], input_data["device_id"]
 322:         pre = sf(workflow_id, backend, clock, u, d, 0)
 323:         j = execute_prefix_steps(pre, input_data, cut_k)
 324:         snap = pre.save(cut_k)
 325:         post = sf(workflow_id, backend, clock, u, d, 1)
 326:         if not post.restore(snap, u, d):
 327:             return ["restore_rejected"]
 328:         err = _run_remaining(post, input_data, m - j)
 329:         if err is not None:
 330:             return ["invalid_next_step"]
 331:         term_diffs = ["workflow_not_terminated"] if post.get_next_step() is not None else []
 332:         post.finalize_resumed_session()
 333:         before = normalize_obs(post.observe(), norm_level)
 334:         post.replay_effect()
 335:         post.replay_effect()
 336:         obs_after = post.observe()
 337:         after = normalize_obs(obs_after, norm_level)
 338:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs_after)
 339:         return sorted(set(diff_normalized_obs(ref_norm, after) + diff_normalized_obs(before, after) + inv_diffs + term_diffs))
 340:     finally:
 341:         _close_backend(backend)
 342:
 343:
 344: def _check_spec_json(
 345:     workflow_id: str,
 346:     input_data: dict[str, Any],
 347:     cut_k: int,
 348:     clock_seed: int,
 349:     bf: Any,
 350:     sf: Any,
 351:     ref_norm: dict[str, Any],
 352:     norm_level: str,
 353: ) -> list[str]:
 354:     clock = _make_clock(clock_seed)
 355:     backend = bf(workflow_id, input_data, clock)
 356:     try:
 357:         m = len(steps_for_input(workflow_id, input_data))
 358:         u, d = input_data["user_id"], input_data["device_id"]
 359:         pre = sf(workflow_id, backend, clock, u, d, 0)
 360:         j = execute_prefix_steps(pre, input_data, cut_k)
 361:         snap = pre.save(cut_k)
 362:         perm_snap = _permute_json_keys(snap)
 363:         post = sf(workflow_id, backend, clock, u, d, 1)
 364:         if not post.restore(perm_snap, u, d):
 365:             return ["restore_rejected"]
 366:         err = _run_remaining(post, input_data, m - j)
 367:         if err is not None:
 368:             return ["invalid_next_step"]
 369:         term_diffs = ["workflow_not_terminated"] if post.get_next_step() is not None else []
 370:         post.finalize_resumed_session()
 371:         obs = post.observe()
 372:         inv_diffs = check_persistent_invariants(workflow_id, backend, obs)
 373:         return sorted(set(diff_normalized_obs(ref_norm, normalize_obs(obs, norm_level)) + inv_diffs + term_diffs))
 374:     finally:
 375:         _close_backend(backend)
 376:
 377:
 378: def find_independent_witness(
 379:     workflow_id: str,
 380:     bf: Any,
 381:     sf: Any,
 382:     inputs: Sequence[dict[str, Any]],
 383:     norm_level: str = "N3",
 384:     clock_seed_base: int = 1000,
 385: ) -> tuple[str, int, str, list[str]] | None:
 386:     """Probe target exclusively against pure-function reference & specification contracts."""
 387:     for inp_idx, inp in enumerate(inputs):
 388:         seed = clock_seed_base + inp_idx * 17
 389:         ref_norm = normalize_obs(reference_observe(workflow_id, inp), norm_level)
 390:         cuts = get_valid_cuts(workflow_id, inp)
 391:         for cp in cuts:
 392:             cut_seed = seed + cp.cut_k
 393:             for spec_name, checker in (
 394:                 ("SPEC_CONT_1", _check_spec_cont_1),
 395:                 ("SPEC_AUTH", _check_spec_auth),
 396:                 ("SPEC_IDEMP", _check_spec_idemp),
 397:                 ("SPEC_JSON", _check_spec_json),
 398:             ):
 399:                 diffs = checker(workflow_id, inp, cp.cut_k, cut_seed, bf, sf, ref_norm, norm_level)
 400:                 if diffs:
 401:                     return (spec_name, inp_idx, str(cp.cut_k), diffs)
 402:
 403:         cut_ids = [c.cut_k for c in cuts]
 404:         for i in range(len(cut_ids)):
 405:             for j in range(i + 1, len(cut_ids)):
 406:                 chain = [cut_ids[i], cut_ids[j]]
 407:                 diffs = _check_spec_cont_2(
 408:                     workflow_id,
 409:                     inp,
 410:                     chain,
 411:                     seed + cut_ids[i] * 10 + cut_ids[j],
 412:                     bf,
 413:                     sf,
 414:                     ref_norm,
 415:                     norm_level,
 416:                 )
 417:                 if diffs:
 418:                     return ("SPEC_CONT_2", inp_idx, ",".join(str(k) for k in chain), diffs)
 419:         for i in range(len(cut_ids)):
 420:             for j in range(i + 1, len(cut_ids)):
 421:                 for k in range(j + 1, len(cut_ids)):
 422:                     chain = [cut_ids[i], cut_ids[j], cut_ids[k]]
 423:                     diffs = _check_spec_cont_2(
 424:                         workflow_id,
 425:                         inp,
 426:                         chain,
 427:                         seed + cut_ids[i] * 100 + cut_ids[j] * 10 + cut_ids[k],
 428:                         bf,
 429:                         sf,
 430:                         ref_norm,
 431:                         norm_level,
 432:                     )
 433:                     if diffs:
 434:                         return ("SPEC_CONT_2", inp_idx, ",".join(str(c) for c in chain), diffs)
 435:     return None
 436:
 437:
 438: def _origin_and_source(spec: MutantSpec) -> tuple[str, str]:
 439:     if spec.mutant_id in PATTERN_SOURCES:
 440:         return ("pattern_inspired", PATTERN_SOURCES[spec.mutant_id])
 441:     return (
 442:         "operator_generated",
 443:         f"Synthetic mutation operator {spec.operator_id} (fault class: {spec.fault_class})",
 444:     )
 445:
 446:
 447: def audit_all_mutants_independently(
 448:     n_inputs: int = 50,
 449:     stress_inputs: int = 200,
 450:     base_seed: int = 20261207,
 451:     norm_level: str = "N3",
 452:     out_csv: Path | None = None,
 453: ) -> dict[str, Any]:
 454:     """Audit golden A/B and all 36 mutants using ONLY independent specification contracts."""
 455:     inputs_by_wf = {
 456:         "A": generate_inputs("A", n_inputs, seed=base_seed + 5100),
 457:         "B": generate_inputs("B", n_inputs, seed=base_seed + 5200),
 458:     }
 459:     stress_by_wf = {
 460:         "A": generate_inputs("A", stress_inputs, seed=base_seed + 9100),
 461:         "B": generate_inputs("B", stress_inputs, seed=base_seed + 9200),
 462:     }
 463:     clock_seed_base = base_seed + 6000
 464:
 465:     # Verify golden SUTs pass 100% of independent specification contracts.
 466:     for wf in ("A", "B"):
 467:         g_witness = find_independent_witness(
 468:             wf,
 469:             sut_pkg.create_backend,
 470:             sut_pkg.create_session,
 471:             inputs_by_wf[wf],
 472:             norm_level=norm_level,
 473:             clock_seed_base=clock_seed_base,
 474:         )
 475:         if g_witness is not None:
 476:             raise AssertionError(f"Golden workflow {wf} violated independent oracle: {g_witness}")
 477:
 478:     pool = build_generated_mutants() + build_pattern_mutants()
 479:     audit_rows: list[AuditRow] = []
 480:     confirmed_faulty: list[str] = []
 481:     confirmed_equivalent: list[str] = []
 482:
 483:     for spec in pool:
 484:         bf, sf = spec.make_factories()
 485:         origin_cat, src_ref = _origin_and_source(spec)
 486:         witness = find_independent_witness(
 487:             spec.workflow,
 488:             bf,
 489:             sf,
 490:             inputs_by_wf[spec.workflow],
 491:             norm_level=norm_level,
 492:             clock_seed_base=clock_seed_base,
 493:         )
 494:         if witness is not None:
 495:             spec_name, inp_idx, cuts_str, diffs = witness
 496:             confirmed_faulty.append(spec.mutant_id)
 497:             if spec.is_equivalent_candidate:
 498:                 raise AssertionError(
 499:                     f"Equivalent candidate {spec.mutant_id} unexpectedly failed independent oracle: {witness}"
 500:                 )
 501:             audit_rows.append(
 502:                 AuditRow(
 503:                     mutant_id=spec.mutant_id,
 504:                     operator_id=spec.operator_id,
 505:                     workflow=spec.workflow,
 506:                     fault_class=spec.fault_class,
 507:                     origin_category=origin_cat,
 508:                     source_reference=src_ref,
 509:                     status="faulty_confirmed",
 510:                     independent_spec_violated=spec_name,
 511:                     independent_input_idx=str(inp_idx),
 512:                     independent_cuts=cuts_str,
 513:                     independent_diff_fields=";".join(diffs),
 514:                     mr_detector=_MR_EXPECTED_LABEL[spec_name],
 515:                     fault_behavior=spec.description,
 516:                     equivalence_or_fault_justification=(
 517:                         f"Violated independent contract {spec_name} on input[{inp_idx}] cut(s)={cuts_str}; "
 518:                         f"diverged fields: {','.join(diffs)}."
 519:                     ),
 520:                 )
 521:             )
 522:         else:
 523:             if not spec.is_equivalent_candidate:
 524:                 raise AssertionError(
 525:                     f"Expected faulty mutant {spec.mutant_id} was NOT caught by independent oracle!"
 526:                 )
 527:             # Stress-check equivalent candidates on fresh inputs.
 528:             extra = find_independent_witness(
 529:                 spec.workflow,
 530:                 bf,
 531:                 sf,
 532:                 stress_by_wf[spec.workflow],
 533:                 norm_level=norm_level,
 534:                 clock_seed_base=base_seed + 19000,
 535:             )
 536:             if extra is not None:
 537:                 raise AssertionError(
 538:                     f"Equivalent candidate {spec.mutant_id} failed {stress_inputs}-input stress check: {extra}"
 539:                 )
 540:             confirmed_equivalent.append(spec.mutant_id)
 541:             audit_rows.append(
 542:                 AuditRow(
 543:                     mutant_id=spec.mutant_id,
 544:                     operator_id=spec.operator_id,
 545:                     workflow=spec.workflow,
 546:                     fault_class=spec.fault_class,
 547:                     origin_category=origin_cat,
 548:                     source_reference=src_ref,
 549:                     status="equivalent_confirmed",
 550:                     independent_spec_violated="",
 551:                     independent_input_idx="",
 552:                     independent_cuts="",
 553:                     independent_diff_fields="",
 554:                     mr_detector="none",
 555:                     fault_behavior=spec.description,
 556:                     equivalence_or_fault_justification=EQUIVALENCE_JUSTIFICATIONS[spec.mutant_id],
 557:                 )
 558:             )
 559:
 560:     if len(confirmed_faulty) != 34 or set(confirmed_equivalent) != {"M02_A_eq", "M18_B_eq"}:
 561:         raise AssertionError(
 562:             f"Unexpected independent audit counts: faulty={len(confirmed_faulty)}, eq={confirmed_equivalent}"
 563:         )
 564:
 565:     if out_csv is not None:
 566:         out_csv.parent.mkdir(parents=True, exist_ok=True)
 567:         with out_csv.open("w", newline="", encoding="utf-8") as handle:
 568:             writer = csv.writer(handle)
 569:             writer.writerow(AUDIT_COLUMNS)
 570:             for row in audit_rows:
 571:                 writer.writerow(row.to_row())
 572:
 573:     return {
 574:         "n_total": len(pool),
 575:         "n_faulty": len(confirmed_faulty),
 576:         "n_equivalent": len(confirmed_equivalent),
 577:         "equivalent_ids": confirmed_equivalent,
 578:         "rows": audit_rows,
 579:     }
 580:
 581:
 582: def main() -> None:
 583:     parser = argparse.ArgumentParser(description="Run independent specification oracle audit on all 36 mutants.")
 584:     parser.add_argument("--out", type=Path, default=Path("tables/mutants_independent_audit.csv"))
 585:     parser.add_argument("--n-inputs", type=int, default=50)
 586:     parser.add_argument("--stress-inputs", type=int, default=200)
 587:     parser.add_argument("--base-seed", type=int, default=20261207)
 588:     args = parser.parse_args()
 589:     res = audit_all_mutants_independently(
 590:         n_inputs=args.n_inputs,
 591:         stress_inputs=args.stress_inputs,
 592:         base_seed=args.base_seed,
 593:         out_csv=args.out,
 594:     )
 595:     print(
 596:         f"[INDEP-AUDIT] Golden A/B=0 violations; audited {res['n_total']} mutants -> "
 597:         f"{res['n_faulty']} faulty confirmed, {res['n_equivalent']} equivalent confirmed "
 598:         f"({', '.join(res['equivalent_ids'])}) -> {args.out}"
 599:     )
 600:
 601:
 602: if __name__ == "__main__":
 603:     main()
```

## Mô hình tham chiếu ở tầng dưới

Workflow A tính hồ sơ cuối, hash tệp, owner và số lần nộp. Workflow B tính tổng tiền, số dư và tồn kho. Đầu vào fallback của Workflow B vẫn phải giữ initial_stock để tránh oracle tự sinh báo động giả.


### Toàn bộ mô-đun

[sut/reference.py L1–L135](../../../sut/reference.py#L1-L135)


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
  23:     has_s1 = "has_dependents" in s1
  24:     has_dependents = bool(s1["has_dependents"]) if has_s1 else False
  25:     if "has_dependents" in input_data and bool(input_data["has_dependents"]) != has_dependents:
  26:         raise ValueError("Inconsistent has_dependents between input_data and steps[1]")
  27:     raw_deps = s2.get("dependents", []) if has_dependents else []
  28:     dependents = [dict(d) if isinstance(d, dict) else d for d in raw_deps]
  29:
  30:     if "raw_content" in s3:
  31:         file_hash = hashlib.sha256(str(s3["raw_content"]).encode("utf-8")).hexdigest()
  32:     elif "file_hash" in s3:
  33:         file_hash = str(s3["file_hash"])
  34:     else:
  35:         file_hash = hashlib.sha256(b"").hexdigest()
  36:
  37:     completed = [1, 2, 3, 4, 5] if has_dependents else [1, 3, 4, 5]
  38:
  39:     return {
  40:         "final_record": {
  41:             "personal_info": {
  42:                 "full_name": str(s1.get("full_name", "")),
  43:                 "email": str(s1.get("email", "")),
  44:                 "national_id": str(s1.get("national_id", "")),
  45:                 "has_dependents": has_dependents,
  46:             },
  47:             "dependents": dependents,
  48:             "attachment_name": str(s3.get("attachment_name", "")),
  49:             "file_hash": file_hash,
  50:             "declared": bool(s4.get("declared", True)),
  51:             "owner": str(input_data["user_id"]),
  52:         },
  53:         "current_step": 5,
  54:         "submitted_count": 1,
  55:         "record_id": "rec_ref_0001",
  56:         "submission_ids": ["rec_ref_0001"],
  57:         "timestamps": [],
  58:         "session_token": "",
  59:         "nonce": "",
  60:         "unordered_tags": [f"step_{s}" for s in completed],
  61:     }
  62:
  63:
  64: def reference_workflow_b(input_data: dict[str, Any]) -> dict[str, Any]:
  65:     """Compute expected raw observation for Workflow B directly from TPC-C order rules."""
  66:     s1 = _lookup_step(input_data, 1)
  67:     s2 = _lookup_step(input_data, 2)
  68:     seed_src = input_data.get("seed_state", input_data)
  69:
  70:     customer_id = str(s1.get("customer_id", ""))
  71:     warehouse_id = str(s1.get("warehouse_id", ""))
  72:     items = [
  73:         {
  74:             "item_id": str(it["item_id"]),
  75:             "qty": int(it["qty"]),
  76:             "unit_price": float(it["unit_price"]),
  77:         }
  78:         for it in s2.get("items", [])
  79:     ]
  80:     total_amount = round(sum(it["qty"] * it["unit_price"] for it in items), 2)
  81:
  82:     initial_balance = float(input_data.get("initial_balance", s1.get("balance", 10000.0)))
  83:     for cust in seed_src.get("customers", []):
  84:         if str(cust["customer_id"]) == customer_id:
  85:             initial_balance = float(cust.get("balance", 10000.0))
  86:             break
  87:     expected_balance = round(initial_balance - total_amount, 2)
  88:
  89:     qty_by_item: dict[str, int] = {}
  90:     for it in items:
  91:         qty_by_item[it["item_id"]] = qty_by_item.get(it["item_id"], 0) + it["qty"]
  92:
  93:     inventory_stock: dict[str, int] = {}
  94:     for inv in seed_src.get("inventory", []):
  95:         if str(inv["warehouse_id"]) == warehouse_id:
  96:             iid = str(inv["item_id"])
  97:             inventory_stock[iid] = int(inv.get("stock", 100)) - qty_by_item.get(iid, 0)
  98:     for it in s2.get("items", []):
  99:         iid = str(it["item_id"])
 100:         if iid not in inventory_stock:
 101:             base_stock = int(it.get("initial_stock", it.get("stock", 100)))
 102:             inventory_stock[iid] = base_stock - qty_by_item[iid]
 103:
 104:     sorted_stock = {iid: inventory_stock[iid] for iid in sorted(inventory_stock)}
 105:
 106:     return {
 107:         "final_order": {
 108:             "customer_id": customer_id,
 109:             "warehouse_id": warehouse_id,
 110:             "items": items,
 111:             "total_amount": total_amount,
 112:             "confirmed": True,
 113:             "owner": str(input_data["user_id"]),
 114:         },
 115:         "current_step": 4,
 116:         "ledger_count": 1,
 117:         "customer_balance": expected_balance,
 118:         "inventory_stock": sorted_stock,
 119:         "order_id": "ord_ref_0001",
 120:         "invoice_no": "inv_ref_0001",
 121:         "ledger_entry_ids": ["led_ref_0001"],
 122:         "timestamps": [],
 123:         "session_token": "",
 124:         "nonce": "",
 125:         "unordered_tags": ["step_1", "step_2", "step_3", "step_4"],
 126:     }
 127:
 128:
 129: def reference_observe(workflow_id: str, input_data: dict[str, Any]) -> dict[str, Any]:
 130:     """Dispatch reference observation computation for workflow ``A`` or ``B``."""
 131:     if workflow_id == "A":
 132:         return reference_workflow_a(input_data)
 133:     if workflow_id == "B":
 134:         return reference_workflow_b(input_data)
 135:     raise ValueError(f"Unsupported workflow_id: {workflow_id!r}")
```

## Liên hệ với sàng lọc và E4

[mut/filter.py](../../../mut/filter.py) dùng hợp đồng độc lập để chọn mẫu. [exp/e4.py](../../../exp/e4.py) phát lại hợp đồng ở đúng lịch và seed nhiễu của witness N3. Xem [tests/test_audit_regressions.py](../../../tests/test_audit_regressions.py) cho các phản ví dụ đã sửa.

## Kiểm tra trạng thái bền vững trước chuẩn hóa

`snapshot_persistent_state` đọc toàn bộ backend để kiểm tra Restore bị từ chối có làm thay đổi dữ liệu. `check_persistent_invariants` đọc orders/ledger hoặc submission store, đối chiếu tham chiếu ID với dữ liệu đã lưu, và trả các đường dẫn diff để MR/oracle báo lỗi. Việc chuẩn hóa ID chỉ phục vụ so sánh hai lần chạy sau các kiểm tra này.

[sut/inspection.py L1–L119](../../../sut/inspection.py#L1-L119)

```python
"""Read-only snapshots and referential/ledger invariants of durable backend state."""

from __future__ import annotations

import copy
from typing import Any


def snapshot_persistent_state(backend: Any) -> Any:
    """Capture all durable rows (including receipts) without consuming noise RNG."""
    connection = getattr(backend, "_conn", None)
    if connection is not None:
        return tuple(connection.iterdump())
    records = getattr(backend, "records", None)
    if callable(records):
        return copy.deepcopy(records())
    raise TypeError(f"Unsupported persistent backend: {type(backend).__name__}")


def check_persistent_invariants(
    workflow_id: str,
    backend: Any,
    obs: dict[str, Any],
) -> list[str]:
    """Verify durable order-ledger/store invariants and observed IDs prior to N3 canonicalization."""
    diffs: set[str] = set()

    if workflow_id == "B":
        conn = getattr(backend, "_conn", None)
        if conn is None:
            return []
        orders_rows = conn.execute(
            "SELECT order_id, op_id, owner, customer_id, warehouse_id, total_amount, confirmed, invoice_no "
            "FROM orders ORDER BY rowid ASC"
        ).fetchall()
        ledger_rows = conn.execute(
            "SELECT entry_id, op_id, order_id, owner, customer_id, warehouse_id, amount, status "
            "FROM ledger_entries ORDER BY rowid ASC"
        ).fetchall()

        orders_by_id = {str(r["order_id"]): r for r in orders_rows}
        entry_ids = {str(r["entry_id"]) for r in ledger_rows}
        ledger_order_ids = {str(r["order_id"]) for r in ledger_rows}

        for order in orders_rows:
            if not str(order["op_id"]):
                diffs.add("sqlite_op_id_missing")
            if str(order["order_id"]) not in ledger_order_ids:
                diffs.add("sqlite_order_missing_ledger")

        for entry in ledger_rows:
            if not str(entry["op_id"]):
                diffs.add("sqlite_op_id_missing")
            oid = str(entry["order_id"])
            if oid not in orders_by_id:
                diffs.add("sqlite_ledger_order_fk")
                continue
            order = orders_by_id[oid]
            if abs(float(entry["amount"]) - float(order["total_amount"])) > 1e-6:
                diffs.add("sqlite_ledger_amount_mismatch")
            if str(entry["op_id"]) != str(order["op_id"]):
                diffs.add("sqlite_op_id_mismatch")
            if (
                str(entry["customer_id"]),
                str(entry["warehouse_id"]),
                str(entry["owner"]),
            ) != (
                str(order["customer_id"]),
                str(order["warehouse_id"]),
                str(order["owner"]),
            ):
                diffs.add("sqlite_ledger_party_mismatch")
            if bool(order["confirmed"]) and str(entry["status"]) != "CONFIRMED":
                diffs.add("sqlite_ledger_status_mismatch")

        # Referential ID verification BEFORE N3 collapses arbitrary strings to id_0/inv_0.
        obs_oid = obs.get("order_id", "")
        obs_inv = obs.get("invoice_no", "")
        if obs_oid is not None and obs_oid != "":
            if not isinstance(obs_oid, str) or obs_oid not in orders_by_id:
                diffs.add("order_id_dangling")
            elif obs_inv is not None and obs_inv != "":
                if not isinstance(obs_inv, str) or str(orders_by_id[obs_oid]["invoice_no"]) != obs_inv:
                    diffs.add("invoice_no_dangling")
        elif obs_inv is not None and obs_inv != "":
            if not isinstance(obs_inv, str) or not any(str(o["invoice_no"]) == obs_inv for o in orders_rows):
                diffs.add("invoice_no_dangling")

        obs_lids = obs.get("ledger_entry_ids", [])
        if not isinstance(obs_lids, list):
            diffs.add("ledger_entry_id_dangling")
        else:
            for eid in obs_lids:
                if not isinstance(eid, str) or eid not in entry_ids:
                    diffs.add("ledger_entry_id_dangling")

    elif workflow_id == "A":
        records_fn = getattr(backend, "records", None)
        if not callable(records_fn):
            return []
        records = records_fn()
        rec_ids = {str(r["record_id"]) for r in records}
        for rec in records:
            if not str(rec.get("op_id", "")):
                diffs.add("store_op_id_missing")

        obs_rid = obs.get("record_id", "")
        if obs_rid is not None and obs_rid != "":
            if not isinstance(obs_rid, str) or obs_rid not in rec_ids:
                diffs.add("record_id_dangling")
        obs_sids = obs.get("submission_ids", [])
        if not isinstance(obs_sids, list):
            diffs.add("submission_id_dangling")
        else:
            for rid in obs_sids:
                if not isinstance(rid, str) or rid not in rec_ids:
                    diffs.add("submission_id_dangling")

    return sorted(diffs)
```
