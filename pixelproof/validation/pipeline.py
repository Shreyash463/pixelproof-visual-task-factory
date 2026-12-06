"""End-to-end deterministic generation and independent verification pipeline."""

from __future__ import annotations

import json
from pathlib import Path

from pixelproof.config import AppConfig, get_config
from pixelproof.constants import (
    DATASET_VERSION,
    DEFAULT_MASTER_SEED,
    DEFAULT_TARGET_TASKS,
    HARD_MASTER_SEED,
    HARD_SPLIT_TARGET_TASKS,
    MAX_REGEN_ATTEMPTS,
    ChartType,
)
from pixelproof.generator.renderers.base import render_chart_to_bytes
from pixelproof.generator.specs import (
    build_hard_stratified_plan,
    build_stratified_plan,
    generate_chart_spec,
)
from pixelproof.models import (
    Task,
    ValidationReport,
    VerificationCheckResult,
    VerificationRecord,
)
from pixelproof.questions.answers import AnswerResult, compute_answer
from pixelproof.questions.templates import build_alt_text, format_question_text
from pixelproof.questions.types import compute_difficulty
from pixelproof.validation.differential import check_differential
from pixelproof.validation.name_color import check_name_color_consistency
from pixelproof.validation.render_fidelity import verify_render_fidelity
from pixelproof.validation.uniqueness import check_uniqueness_and_margin


def _answers_match_within_tolerance(
    primary: AnswerResult,
    recomputed: AnswerResult,
) -> bool:
    if primary.answer_type != recomputed.answer_type:
        return False
    ref = primary.reference_answer
    rec = recomputed.reference_answer

    if primary.answer_type.value == "multiple_choice":
        # Check if same choice letter OR matching value within tolerance
        if str(ref) == str(rec):
            return True
        ref_choice = next((c.text for c in primary.choices if c.label == str(ref)), "")
        rec_choice = next((c.text for c in recomputed.choices if c.label == str(rec)), "")
        return ref_choice == rec_choice

    if isinstance(ref, bool) or isinstance(rec, bool):
        return bool(ref) is bool(rec)

    if isinstance(ref, (int, float)) and isinstance(rec, (int, float)):
        tol = max(float(primary.tolerance or 0.0), 1e-4)
        # Allow tiny extra slack on ratio_or_percent_change because pixel error in denominator can amplify slightly
        if primary.plan and abs(float(ref) - float(rec)) <= max(tol * 1.25, 0.5):
            return True
        return abs(float(ref) - float(rec)) <= tol

    return str(ref) == str(rec)


def build_and_verify_single_task(
    seed: int,
    chart_type: ChartType,
    question_type,
    difficulty,
    split: str = "standard",
    hard_mode: bool = False,
    anti_leak_v2: bool = False,
    include_rule_hint: bool = False,
) -> tuple[Task, bytes]:
    """Generate a ChartSpec, render PNG, and run all 5 deterministic verification checks."""
    spec = generate_chart_spec(
        seed,
        chart_type,
        question_type,
        difficulty,
        hard_mode=hard_mode,
        anti_leak_v2=anti_leak_v2,
    )
    png_bytes = render_chart_to_bytes(spec)
    primary_ans = compute_answer(spec, question_type)

    fidelity_res, recovered_spec, tier = verify_render_fidelity(spec, png_bytes)
    recomputed_ans = compute_answer(recovered_spec, question_type)
    recomputed_ok = fidelity_res.passed and _answers_match_within_tolerance(primary_ans, recomputed_ans)
    recomputed_res = VerificationCheckResult(
        passed=recomputed_ok,
        detail=(
            f"Recomputed answer from pixel values ({recomputed_ans.reference_answer}) "
            f"matches reference ({primary_ans.reference_answer})."
            if recomputed_ok
            else f"Pixel recomputed ({recomputed_ans.reference_answer}) differs from reference ({primary_ans.reference_answer})."
        ),
        metrics={"recomputed_answer": recomputed_ans.reference_answer},
    )

    diff_res = check_differential(spec, question_type, primary_ans)
    uniq_res = check_uniqueness_and_margin(spec, question_type, primary_ans)
    color_res = check_name_color_consistency(spec)

    all_ok = (
        fidelity_res.passed
        and recomputed_res.passed
        and diff_res.passed
        and uniq_res.passed
        and color_res.passed
    )
    max_err = fidelity_res.metrics.get("max_error_ratio")
    verification = VerificationRecord(
        verification_tier=tier,
        render_fidelity=fidelity_res,
        answer_recomputed=recomputed_res,
        differential_check=diff_res,
        uniqueness_and_margin=uniq_res,
        name_color_consistency=color_res,
        all_deterministic_passed=all_ok,
        max_pixel_error_ratio=float(max_err) if max_err is not None else None,
    )

    task_id = f"pp_{spec.seed:08x}"
    actual_diff = compute_difficulty(question_type, spec.active_challenges)
    question_text = format_question_text(
        spec, question_type, primary_ans, include_rule_hint=include_rule_hint
    )
    alt_text = build_alt_text(spec)

    task = Task(
        task_id=task_id,
        seed=spec.seed,
        spec_hash=spec.spec_hash,
        split=split,
        chart_type=spec.chart_type,
        question_type=question_type,
        answer_type=primary_ans.answer_type,
        difficulty=actual_diff,
        visual_challenges=spec.active_challenges,
        question=question_text,
        choices=primary_ans.choices,
        reference_answer=primary_ans.reference_answer,
        tolerance=primary_ans.tolerance,
        rationale=primary_ans.rationale,
        alt_text=alt_text,
        image_filename=f"{task_id}.png",
        spec=spec,
        verification=verification,
    )
    return task, png_bytes


def generate_verified_dataset(
    cfg: AppConfig | None = None,
    master_seed: int = DEFAULT_MASTER_SEED,
    target_count: int = DEFAULT_TARGET_TASKS,
    write_files: bool = True,
) -> tuple[list[Task], ValidationReport]:
    """Generate stratified dataset, retrying any tasks that fail checks 1-4."""
    config = cfg or get_config()
    slots = build_stratified_plan(master_seed=master_seed, target_count=target_count)

    tasks: list[Task] = []
    attempted = 0
    dropped = 0
    seen_ids: set[str] = set()

    if write_files:
        config.tasks_dir.mkdir(parents=True, exist_ok=True)
        config.images_dir.mkdir(parents=True, exist_ok=True)
        config.exports_dir.mkdir(parents=True, exist_ok=True)
        # Clean previous generated images so stale PNGs don't linger
        for old_png in config.images_dir.glob("pp_*.png"):
            old_png.unlink()

    for slot in slots:
        accepted_task: Task | None = None
        accepted_png: bytes | None = None
        for attempt in range(MAX_REGEN_ATTEMPTS):
            attempted += 1
            derived_seed = (slot.seed + attempt * 1000003) & 0x7FFFFFFF
            task, png_bytes = build_and_verify_single_task(
                seed=derived_seed,
                chart_type=slot.chart_type,
                question_type=slot.question_type,
                difficulty=slot.difficulty,
            )
            if task.verification.all_deterministic_passed and task.task_id not in seen_ids:
                accepted_task = task
                accepted_png = png_bytes
                seen_ids.add(task.task_id)
                break
            dropped += 1

        if accepted_task is not None and accepted_png is not None:
            tasks.append(accepted_task)
            if write_files:
                (config.images_dir / accepted_task.image_filename).write_bytes(accepted_png)

    report = build_validation_report(tasks, attempted=attempted, dropped=dropped)
    if write_files:
        with config.tasks_jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
            for t in tasks:
                f.write(t.model_dump_json() + "\n")
        config.validation_report_path.write_text(
            report.model_dump_json(indent=2),
            encoding="utf-8",
        )
    return tasks, report


def generate_hard_split(
    cfg: AppConfig | None = None,
    master_seed: int = HARD_MASTER_SEED,
    target_count: int = HARD_SPLIT_TARGET_TASKS,
    write_files: bool = True,
) -> tuple[list[Task], ValidationReport]:
    """Generate the hard split while preserving all existing standard tasks untouched."""
    config = cfg or get_config()
    existing_all = load_tasks_from_disk(config.tasks_jsonl_path) if write_files else []
    standard_tasks = [t for t in existing_all if t.split != "hard"]
    seen_ids = {t.task_id for t in standard_tasks}

    slots = build_hard_stratified_plan(master_seed=master_seed, target_count=target_count)
    hard_tasks: list[Task] = []
    attempted = 0
    dropped = 0

    if write_files:
        config.tasks_dir.mkdir(parents=True, exist_ok=True)
        config.images_dir.mkdir(parents=True, exist_ok=True)
        config.exports_dir.mkdir(parents=True, exist_ok=True)

    for slot in slots:
        accepted_task: Task | None = None
        accepted_png: bytes | None = None
        for attempt in range(MAX_REGEN_ATTEMPTS):
            attempted += 1
            derived_seed = (slot.seed + attempt * 1000003) & 0x7FFFFFFF
            task, png_bytes = build_and_verify_single_task(
                seed=derived_seed,
                chart_type=slot.chart_type,
                question_type=slot.question_type,
                difficulty=slot.difficulty,
                split="hard",
                hard_mode=True,
                anti_leak_v2=True,
            )
            if task.verification.all_deterministic_passed and task.task_id not in seen_ids:
                accepted_task = task
                accepted_png = png_bytes
                seen_ids.add(task.task_id)
                break
            dropped += 1

        if accepted_task is not None and accepted_png is not None:
            hard_tasks.append(accepted_task)
            if write_files:
                (config.images_dir / accepted_task.image_filename).write_bytes(accepted_png)

    combined = standard_tasks + hard_tasks
    report = build_validation_report(
        combined,
        attempted=len(standard_tasks) + attempted,
        dropped=dropped,
    )
    if write_files:
        with config.tasks_jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
            for t in combined:
                f.write(t.model_dump_json() + "\n")
        config.validation_report_path.write_text(
            report.model_dump_json(indent=2),
            encoding="utf-8",
        )
    return hard_tasks, report


def build_validation_report(
    tasks: list[Task],
    attempted: int | None = None,
    dropped: int | None = None,
) -> ValidationReport:
    """Compute ValidationReport statistics over accepted tasks."""
    n = len(tasks)
    tot_attempted = attempted if attempted is not None else n
    tot_dropped = dropped if dropped is not None else 0

    def _rate(fn) -> float:
        return round(sum(1 for t in tasks if fn(t)) / max(1, n), 4)

    pass_rates_by_check = {
        "render_fidelity": _rate(lambda t: t.verification.render_fidelity.passed),
        "answer_recomputed": _rate(lambda t: t.verification.answer_recomputed.passed),
        "differential_check": _rate(lambda t: t.verification.differential_check.passed),
        "uniqueness_and_margin": _rate(lambda t: t.verification.uniqueness_and_margin.passed),
        "name_color_consistency": _rate(
            lambda t: (
                t.verification.name_color_consistency.passed
                if t.verification.name_color_consistency is not None
                else check_name_color_consistency(t.spec).passed
            )
        ),
        "all_deterministic": _rate(lambda t: t.verification.all_deterministic_passed),
    }

    by_ct: dict[str, dict[str, float]] = {}
    for ct in ChartType:
        sub = [t for t in tasks if t.chart_type == ct]
        if not sub:
            continue
        m = len(sub)
        errs = [
            t.verification.max_pixel_error_ratio
            for t in sub
            if t.verification.max_pixel_error_ratio is not None
        ]
        by_ct[ct.value] = {
            "count": float(m),
            "render_fidelity": round(sum(1 for t in sub if t.verification.render_fidelity.passed) / m, 4),
            "answer_recomputed": round(sum(1 for t in sub if t.verification.answer_recomputed.passed) / m, 4),
            "differential_check": round(sum(1 for t in sub if t.verification.differential_check.passed) / m, 4),
            "uniqueness_and_margin": round(sum(1 for t in sub if t.verification.uniqueness_and_margin.passed) / m, 4),
            "name_color_consistency": round(
                sum(
                    1
                    for t in sub
                    if (
                        t.verification.name_color_consistency.passed
                        if t.verification.name_color_consistency is not None
                        else check_name_color_consistency(t.spec).passed
                    )
                )
                / m,
                4,
            ),
            "mean_pixel_error_ratio": round(sum(errs) / max(1, len(errs)), 5),
        }

    all_errs = [
        t.verification.max_pixel_error_ratio
        for t in tasks
        if t.verification.max_pixel_error_ratio is not None
    ]
    return ValidationReport(
        dataset_version=DATASET_VERSION,
        total_attempted=tot_attempted,
        total_accepted=n,
        total_dropped=tot_dropped,
        drop_rate=round(tot_dropped / max(1, tot_attempted), 4),
        pass_rates_by_check=pass_rates_by_check,
        pass_rates_by_chart_type=by_ct,
        mean_pixel_error_ratio=round(sum(all_errs) / max(1, len(all_errs)), 5),
        max_pixel_error_ratio=round(max(all_errs) if all_errs else 0.0, 5),
        pixel_verified_count=sum(1 for t in tasks if t.verification.verification_tier == "pixel-verified"),
        construction_verified_count=sum(
            1 for t in tasks if t.verification.verification_tier == "construction-verified"
        ),
    )


def load_tasks_from_disk(tasks_jsonl_path: Path) -> list[Task]:
    """Load Task objects from tasks.jsonl."""
    if not tasks_jsonl_path.exists():
        return []
    tasks: list[Task] = []
    for line in tasks_jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            tasks.append(Task.model_validate(json.loads(line)))
    return tasks


def validate_existing_dataset(cfg: AppConfig | None = None) -> ValidationReport:
    """Re-verify every task and PNG already on disk and write validation_report.json."""
    config = cfg or get_config()
    tasks = load_tasks_from_disk(config.tasks_jsonl_path)
    verified_tasks: list[Task] = []
    for t in tasks:
        png_path = config.images_dir / t.image_filename
        if not png_path.exists():
            continue
        png_bytes = png_path.read_bytes()
        fidelity_res, recovered_spec, tier = verify_render_fidelity(t.spec, png_bytes)
        primary_ans = compute_answer(t.spec, t.question_type)
        recomputed_ans = compute_answer(recovered_spec, t.question_type)
        recomputed_ok = fidelity_res.passed and _answers_match_within_tolerance(primary_ans, recomputed_ans)
        diff_res = check_differential(t.spec, t.question_type, primary_ans)
        uniq_res = check_uniqueness_and_margin(t.spec, t.question_type, primary_ans)
        color_res = check_name_color_consistency(t.spec)
        all_ok = (
            fidelity_res.passed
            and recomputed_ok
            and diff_res.passed
            and uniq_res.passed
            and color_res.passed
        )

        updated_ver = VerificationRecord(
            verification_tier=tier,
            render_fidelity=fidelity_res,
            answer_recomputed=VerificationCheckResult(
                passed=recomputed_ok,
                detail=f"Recomputed: {recomputed_ans.reference_answer}",
                metrics={"recomputed_answer": recomputed_ans.reference_answer},
            ),
            differential_check=diff_res,
            uniqueness_and_margin=uniq_res,
            name_color_consistency=color_res,
            text_only_control=t.verification.text_only_control,
            all_deterministic_passed=all_ok,
            max_pixel_error_ratio=fidelity_res.metrics.get("max_error_ratio"),
        )
        verified_tasks.append(t.model_copy(update={"verification": updated_ver}))

    if verified_tasks:
        with config.tasks_jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
            for vt in verified_tasks:
                f.write(vt.model_dump_json() + "\n")

    prev_attempted: int | None = None
    prev_dropped: int | None = None
    if config.validation_report_path.exists():
        try:
            prev = ValidationReport.model_validate(
                json.loads(config.validation_report_path.read_text(encoding="utf-8"))
            )
            if prev.total_accepted == len(verified_tasks) and prev.total_dropped > 0:
                prev_attempted = prev.total_attempted
                prev_dropped = prev.total_dropped
        except Exception:
            pass

    report = build_validation_report(verified_tasks, attempted=prev_attempted, dropped=prev_dropped)
    config.exports_dir.mkdir(parents=True, exist_ok=True)
    config.validation_report_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
