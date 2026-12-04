"""Surgical migration for Fix 2 (hard split), Fix 4 (color-neutral metro names), and Fix 7 (question wording)."""

from __future__ import annotations

from pixelproof.config import get_config
from pixelproof.constants import (
    HARD_MASTER_SEED,
    HARD_SPLIT_TARGET_TASKS,
    MAX_REGEN_ATTEMPTS,
    QuestionType,
)
from pixelproof.evaluation.runner import mark_stale_records
from pixelproof.questions.answers import compute_answer
from pixelproof.questions.templates import format_question_text
from pixelproof.validation.name_color import check_name_color_consistency
from pixelproof.validation.pipeline import (
    build_and_verify_single_task,
    generate_hard_split,
    load_tasks_from_disk,
    validate_existing_dataset,
)


def main() -> None:
    cfg = get_config()
    tasks = load_tasks_from_disk(cfg.tasks_jsonl_path)
    standard_only = [t for t in tasks if t.split != "hard"]
    existing_hard = [t for t in tasks if t.split == "hard"]

    updated_standard = []
    color_regenerated: list[str] = []
    wording_updated: list[str] = []
    stale_ids: set[str] = set()

    for t in standard_only:
        color_chk = check_name_color_consistency(t.spec)
        if not color_chk.passed or not t.verification.all_deterministic_passed:
            # Rebuild with retry loop until all 5 deterministic gates pass, keeping original task_id
            rebuilt = None
            rebuilt_png = None
            for attempt in range(MAX_REGEN_ATTEMPTS):
                cand_seed = (t.seed + attempt * 1000003) & 0x7FFFFFFF
                cand, cand_png = build_and_verify_single_task(
                    cand_seed, t.chart_type, t.question_type, t.difficulty
                )
                if cand.verification.all_deterministic_passed:
                    rebuilt, rebuilt_png = cand, cand_png
                    break
            assert rebuilt is not None and rebuilt_png is not None, f"Could not fix {t.task_id}"
            (cfg.images_dir / t.image_filename).write_bytes(rebuilt_png)
            updated_standard.append(
                rebuilt.model_copy(
                    update={"task_id": t.task_id, "image_filename": t.image_filename, "split": "standard"}
                )
            )
            color_regenerated.append(t.task_id)
            stale_ids.add(t.task_id)
            continue

        # Apply Fix 7 wording polish keeping spec & answers identical
        ans = compute_answer(t.spec, t.question_type)
        new_q = format_question_text(t.spec, t.question_type, ans)
        if new_q != t.question:
            wording_updated.append(t.task_id)
            if t.question_type == QuestionType.RANK_K or t.chart_type.value == "scatter":
                stale_ids.add(t.task_id)
            updated_standard.append(t.model_copy(update={"question": new_q}))
        else:
            updated_standard.append(t)

    combined = updated_standard + existing_hard
    with cfg.tasks_jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
        for t in combined:
            f.write(t.model_dump_json() + "\n")

    marked = mark_stale_records(cfg.results_dir, stale_ids)
    if len(existing_hard) < HARD_SPLIT_TARGET_TASKS:
        with cfg.tasks_jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
            for t in updated_standard:
                f.write(t.model_dump_json() + "\n")
        hard_tasks, _ = generate_hard_split(
            cfg, master_seed=HARD_MASTER_SEED, target_count=HARD_SPLIT_TARGET_TASKS
        )
    else:
        hard_tasks = existing_hard
    report = validate_existing_dataset(cfg)
    print(
        f"Standard={len(updated_standard)}, Rebuilt={len(color_regenerated)}, "
        f"WordingUpdated={len(wording_updated)}, StaleMarked={marked} ({len(stale_ids)} task_ids), "
        f"HardTotal={len(hard_tasks)}, Total={report.total_accepted}, "
        f"PassRates={report.pass_rates_by_check}"
    )


if __name__ == "__main__":
    main()
