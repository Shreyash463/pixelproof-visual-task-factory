"""Statistical aggregation (Wilson 95% CI, Newcombe difference CIs, split breakdowns, disagreements)."""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime

from pixelproof.config import AppConfig, get_config
from pixelproof.constants import (
    DATASET_VERSION,
    PROMPT_VERSION,
    WILSON_Z_95,
    ChallengeType,
    ChartType,
    Difficulty,
    QuestionType,
)
from pixelproof.evaluation.runner import load_existing_records
from pixelproof.models import AccuracyWithCI, ModelPredictionRecord, Task, ValidationReport
from pixelproof.validation.pipeline import build_validation_report, load_tasks_from_disk
from pixelproof.validation.text_only import expected_chance_baseline, identify_image_required_core


def wilson_ci(correct: int, total: int, z: float = WILSON_Z_95) -> tuple[float, float]:
    """Compute Wilson score 95% confidence interval for a binomial proportion."""
    if total <= 0:
        return 0.0, 0.0
    p = correct / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)


def newcombe_diff_ci(
    k1: int,
    n1: int,
    k2: int,
    n2: int,
    z: float = WILSON_Z_95,
) -> tuple[float, float, float, bool]:
    """Compute Newcombe-Wilson 95% CI for difference (p1 - p2) in percentage points.

    Returns (diff_pp, ci_low_pp, ci_high_pp, is_significant).
    """
    if n1 <= 0 or n2 <= 0:
        return 0.0, 0.0, 0.0, False
    p1 = k1 / n1
    p2 = k2 / n2
    l1, u1 = wilson_ci(k1, n1, z=z)
    l2, u2 = wilson_ci(k2, n2, z=z)
    diff = p1 - p2
    lo = diff - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = diff + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    diff_pp = round(diff * 100.0, 2)
    lo_pp = round(lo * 100.0, 2)
    hi_pp = round(hi * 100.0, 2)
    is_sig = not (lo_pp <= 0.0 <= hi_pp)
    return diff_pp, lo_pp, hi_pp, is_sig


def compute_accuracy_ci(records: list[ModelPredictionRecord]) -> AccuracyWithCI:
    """Compute accuracy, Wilson 95% CI, and parse failure count from prediction records."""
    tot = len(records)
    cor = sum(1 for r in records if r.is_correct)
    pf = sum(1 for r in records if r.parse_failed)
    acc = round(cor / tot, 4) if tot > 0 else 0.0
    lo, hi = wilson_ci(cor, tot)
    return AccuracyWithCI(
        correct=cor,
        total=tot,
        accuracy=acc,
        ci_low=lo,
        ci_high=hi,
        parse_failures=pf,
    )


def _group_breakdown(
    records: list[ModelPredictionRecord],
    task_map: dict[str, Task],
    key_fn,
    ordered_keys: list[str],
) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for k in ordered_keys:
        sub = [r for r in records if r.task_id in task_map and key_fn(task_map[r.task_id]) == k]
        if sub:
            out[k] = compute_accuracy_ci(sub).model_dump()
    return out


def _challenge_penalty_table(
    records: list[ModelPredictionRecord],
    task_map: dict[str, Task],
) -> list[dict]:
    table: list[dict] = []
    for ch in ChallengeType:
        with_ch = [r for r in records if r.task_id in task_map and ch in task_map[r.task_id].visual_challenges]
        without_ch = [r for r in records if r.task_id in task_map and ch not in task_map[r.task_id].visual_challenges]
        if not with_ch or not without_ch:
            continue
        acc_with = compute_accuracy_ci(with_ch)
        acc_without = compute_accuracy_ci(without_ch)
        diff_pp, ci_lo_pp, ci_hi_pp, is_sig = newcombe_diff_ci(
            acc_without.correct,
            acc_without.total,
            acc_with.correct,
            acc_with.total,
        )
        table.append({
            "challenge": ch.value,
            "with_count": acc_with.total,
            "without_count": acc_without.total,
            "with_challenge": acc_with.model_dump(),
            "without_challenge": acc_without.model_dump(),
            "penalty_percentage_points": diff_pp,
            "diff_ci_low_pp": ci_lo_pp,
            "diff_ci_high_pp": ci_hi_pp,
            "is_significant": is_sig,
            "significance_label": "significant" if is_sig else "not significant",
        })
    table.sort(key=lambda row: row["penalty_percentage_points"], reverse=True)
    return table


def _top_failure_modes(
    records: list[ModelPredictionRecord],
    task_map: dict[str, Task],
) -> list[dict]:
    """Identify top failure categories (by question_type + active challenge) with 3-5 example task_ids."""
    wrong = [r for r in records if not r.is_correct and r.task_id in task_map]
    buckets: dict[str, list[dict]] = {}
    for r in wrong:
        t = task_map[r.task_id]
        label = (
            f"{t.question_type.value} + {t.visual_challenges[0].value}"
            if t.visual_challenges
            else f"{t.question_type.value} ({t.chart_type.value})"
        )
        buckets.setdefault(label, []).append({
            "task_id": t.task_id,
            "split": t.split,
            "chart_type": t.chart_type.value,
            "question_type": t.question_type.value,
            "difficulty": t.difficulty.value,
            "challenges": [c.value for c in t.visual_challenges],
            "question": t.question,
            "model": r.model,
            "model_answer": r.parsed_answer,
            "reference_answer": t.reference_answer,
            "parse_failed": r.parse_failed,
        })

    ranked = sorted(buckets.items(), key=lambda kv: len(kv[1]), reverse=True)[:5]
    return [
        {
            "failure_mode": mode_name,
            "failure_count": len(items),
            "examples": items[:5],
        }
        for mode_name, items in ranked
    ]


def _build_split_block(
    recs: list[ModelPredictionRecord],
    task_map: dict[str, Task],
    core_ids: set[str],
) -> dict:
    core_recs = [r for r in recs if r.task_id in core_ids]
    return {
        "overall": compute_accuracy_ci(recs).model_dump(),
        "image_required_core": compute_accuracy_ci(core_recs).model_dump(),
        "by_chart_type": _group_breakdown(
            recs, task_map, lambda t: t.chart_type.value, [ct.value for ct in ChartType]
        ),
        "by_question_type": _group_breakdown(
            recs, task_map, lambda t: t.question_type.value, [qt.value for qt in QuestionType]
        ),
        "by_difficulty": _group_breakdown(
            recs, task_map, lambda t: t.difficulty.value, [d.value for d in Difficulty]
        ),
        "challenge_penalties": _challenge_penalty_table(recs, task_map),
    }


def _find_model_disagreements(
    all_image_records_by_model: dict[str, list[ModelPredictionRecord]],
    task_map: dict[str, Task],
    limit: int = 24,
) -> list[dict]:
    """Find tasks evaluated by 2+ models where models disagree on correctness."""
    by_task: dict[str, dict[str, ModelPredictionRecord]] = {}
    for m_name, recs in all_image_records_by_model.items():
        for r in recs:
            by_task.setdefault(r.task_id, {})[m_name] = r

    disagreements: list[dict] = []
    for tid, preds in by_task.items():
        if len(preds) < 2 or tid not in task_map:
            continue
        outcomes = {p.is_correct for p in preds.values()}
        if len(outcomes) < 2:
            continue
        t = task_map[tid]
        disagreements.append({
            "task_id": tid,
            "split": t.split,
            "chart_type": t.chart_type.value,
            "question_type": t.question_type.value,
            "difficulty": t.difficulty.value,
            "challenges": [c.value for c in t.visual_challenges],
            "question": t.question,
            "reference_answer": t.reference_answer,
            "image_url": f"/api/tasks/{tid}/image",
            "predictions": {
                m_name: {
                    "parsed_answer": rec.parsed_answer,
                    "is_correct": rec.is_correct,
                    "parse_failed": rec.parse_failed,
                    "latency_ms": rec.latency_ms,
                }
                for m_name, rec in preds.items()
            },
        })
    # Prioritize hard split and multi-model coverage
    disagreements.sort(key=lambda d: (-len(d["predictions"]), 0 if d["split"] == "hard" else 1, d["task_id"]))
    return disagreements[:limit]


def generate_summary_and_report(cfg: AppConfig | None = None) -> dict:
    """Aggregate all stored evaluation JSONL files into data/results/summary.json and docs/RESULTS.md."""
    config = cfg or get_config()
    tasks = load_tasks_from_disk(config.tasks_jsonl_path)
    task_map = {t.task_id: t for t in tasks}

    if config.validation_report_path.exists():
        val_report = ValidationReport.model_validate(
            json.loads(config.validation_report_path.read_text(encoding="utf-8"))
        )
    else:
        val_report = build_validation_report(tasks)

    metadata_path = config.results_dir / "run_metadata.json"
    run_meta = json.loads(metadata_path.read_text(encoding="utf-8")) if metadata_path.exists() else {}

    model_files = sorted(config.results_dir.glob("*.jsonl")) if config.results_dir.exists() else []
    all_image_records_by_model: dict[str, list[ModelPredictionRecord]] = {}
    text_only_records: list[ModelPredictionRecord] = []

    for mf in model_files:
        recs_dict = load_existing_records(mf)
        img_recs = [r for (_, m), r in recs_dict.items() if m == "image" and r.task_id in task_map]
        txt_recs = [r for (_, m), r in recs_dict.items() if m == "text_only" and r.task_id in task_map]
        if img_recs:
            m_name = img_recs[0].model
            all_image_records_by_model[m_name] = img_recs
        if txt_recs:
            text_only_records.extend(txt_recs)

    text_by_task: dict[str, ModelPredictionRecord] = {r.task_id: r for r in text_only_records}
    core_ids = set(identify_image_required_core(tasks, text_by_task))
    chance_info = expected_chance_baseline(tasks)

    text_by_split: dict[str, dict] = {}
    for sp in ("standard", "hard"):
        sp_tasks = [t for t in tasks if t.split == sp]
        sp_txt = [r for r in text_by_task.values() if task_map[r.task_id].split == sp]
        sp_core = [t for t in sp_tasks if t.task_id in core_ids]
        text_by_split[sp] = {
            "covered": len(sp_txt),
            "total_tasks": len(sp_tasks),
            "accuracy_ci": compute_accuracy_ci(sp_txt).model_dump(),
            "chance_baseline": expected_chance_baseline(sp_tasks),
            "image_required_core_count": len(sp_core),
            "solved_without_image_count": len(sp_tasks) - len(sp_core),
        }

    text_only_summary = {
        "covered": len(text_by_task),
        "total_tasks": len(tasks),
        "accuracy_ci": compute_accuracy_ci(list(text_by_task.values())).model_dump(),
        "chance_baseline": chance_info,
        "image_required_core_count": len(core_ids),
        "solved_without_image_count": len(tasks) - len(core_ids),
        "by_split": text_by_split,
    }

    models_summary: dict[str, dict] = {}
    combined_records: list[ModelPredictionRecord] = []
    for model_name, recs in all_image_records_by_model.items():
        combined_records.extend(recs)
        meta_info = (run_meta.get("models") or {}).get(model_name, {})
        role = meta_info.get("role", "evaluated")
        target_cov = meta_info.get("image_target", len(tasks))
        is_complete = bool(meta_info.get("complete", len(recs) >= target_cov))

        all_block = _build_split_block(recs, task_map, core_ids)
        std_recs = [r for r in recs if task_map[r.task_id].split == "standard"]
        hard_recs = [r for r in recs if task_map[r.task_id].split == "hard"]
        std_block = _build_split_block(std_recs, task_map, core_ids)
        hard_block = _build_split_block(hard_recs, task_map, core_ids)

        models_summary[model_name] = {
            "model": model_name,
            "role": role,
            "coverage": len(recs),
            "target_coverage": target_cov,
            "total_dataset_tasks": len(tasks),
            "status": "complete" if is_complete else "partial",
            **all_block,
            "by_split": {
                "standard": std_block["overall"],
                "hard": hard_block["overall"],
            },
            "by_split_image_core": {
                "standard": std_block["image_required_core"],
                "hard": hard_block["image_required_core"],
            },
            "split_breakdowns": {
                "all": all_block,
                "standard": std_block,
                "hard": hard_block,
            },
            "top_failure_modes": _top_failure_modes(recs, task_map),
            "avg_latency_ms": round(sum(r.latency_ms for r in recs) / max(1, len(recs)), 1),
        }

    dist_chart = {ct.value: sum(1 for t in tasks if t.chart_type == ct) for ct in ChartType}
    dist_question = {qt.value: sum(1 for t in tasks if t.question_type == qt) for qt in QuestionType}
    dist_diff = {d.value: sum(1 for t in tasks if t.difficulty == d) for d in Difficulty}
    dist_challenge = {
        ch.value: sum(1 for t in tasks if ch in t.visual_challenges) for ch in ChallengeType
    }
    dist_split = {
        "standard": sum(1 for t in tasks if t.split == "standard"),
        "hard": sum(1 for t in tasks if t.split == "hard"),
    }
    tasks_with_challenges = sum(1 for t in tasks if len(t.visual_challenges) > 0)

    status = run_meta.get("status")
    if not models_summary:
        status = "evaluation_pending_key" if not config.gemini_api_key else "not_evaluated"

    summary = {
        "dataset_version": DATASET_VERSION,
        "prompt_version": run_meta.get("prompt_version", PROMPT_VERSION),
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "evaluation_status": status,
        "dataset": {
            "total_tasks": len(tasks),
            "tasks_with_challenges": tasks_with_challenges,
            "challenge_ratio": round(tasks_with_challenges / max(1, len(tasks)), 4),
            "by_split": dist_split,
            "by_chart_type": dist_chart,
            "by_question_type": dist_question,
            "by_difficulty": dist_diff,
            "by_challenge": dist_challenge,
        },
        "validation": val_report.model_dump(),
        "text_only_control": text_only_summary,
        "models": models_summary,
        "disagreements": _find_model_disagreements(all_image_records_by_model, task_map),
        "combined_failure_modes": _top_failure_modes(combined_records, task_map),
    }

    config.results_dir.mkdir(parents=True, exist_ok=True)
    config.summary_json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    config.docs_dir.mkdir(parents=True, exist_ok=True)
    config.results_md_path.write_text(render_results_markdown(summary), encoding="utf-8")
    return summary


def render_results_markdown(summary: dict) -> str:
    """Render docs/RESULTS.md strictly from summary.json values."""
    ds = summary["dataset"]
    val = summary["validation"]
    toc = summary["text_only_control"]
    models: dict = summary.get("models", {})
    by_split = ds.get("by_split", {})

    lines = [
        "# PixelProof Evaluation Results",
        "",
        f"> Generated automatically from `data/results/summary.json` at `{summary['generated_at_utc']}`.",
        f"> Evaluation status: **{summary['evaluation_status']}** | Prompt version: `{summary['prompt_version']}`",
        "",
        "## 1. Dataset & Independent Verification Summary",
        "",
        f"- **Total accepted tasks:** {ds['total_tasks']} (standard: {by_split.get('standard', ds['total_tasks'])}, hard: {by_split.get('hard', 0)})",
        f"- **Tasks with ≥1 visual challenge:** {ds['tasks_with_challenges']} ({ds['challenge_ratio'] * 100:.1f}%)",
        f"- **Pixel-verified tasks:** {val['pixel_verified_count']} / {val['total_accepted']} (construction-verified: {val['construction_verified_count']})",
        f"- **Pixel recovery error:** mean `{val['mean_pixel_error_ratio'] * 100:.3f}%`, max `{val['max_pixel_error_ratio'] * 100:.3f}%` (threshold: `1.500%`)",
        "",
        "### Verification Pass Rates",
        "",
        "| Check | Pass Rate |",
        "| --- | ---: |",
    ]
    for chk, rate in val["pass_rates_by_check"].items():
        lines.append(f"| `{chk}` | {rate * 100:.2f}% |")

    lines.extend([
        "",
        "## 2. Text-Only Control Baseline",
        "",
        f"- **Text-only covered:** {toc['covered']} / {toc['total_tasks']} tasks",
        f"- **Text-only accuracy:** {toc['accuracy_ci']['accuracy'] * 100:.2f}% (95% Wilson CI: [{toc['accuracy_ci']['ci_low'] * 100:.2f}%, {toc['accuracy_ci']['ci_high'] * 100:.2f}%])",
        f"- **Expected random-chance baseline (MC + Boolean):** {toc['chance_baseline']['overall_chance'] * 100:.2f}%",
        f"- **Image-required core tasks (not solved text-only):** {toc['image_required_core_count']} / {toc['total_tasks']}",
    ])
    for sp, sp_toc in (toc.get("by_split") or {}).items():
        if sp_toc["total_tasks"] > 0:
            lines.append(
                f"  - `{sp}` split: {sp_toc['accuracy_ci']['accuracy'] * 100:.2f}% text-only "
                f"({sp_toc['solved_without_image_count']}/{sp_toc['covered']} leaked, "
                f"image-required core: {sp_toc['image_required_core_count']}/{sp_toc['total_tasks']})"
            )

    lines.extend(["", "## 3. Model Comparison (Headline: Image-Required Core Accuracy)", ""])
    if not models:
        lines.append("_No model evaluation runs recorded yet. Provide `GEMINI_API_KEY` and run `python -m pixelproof evaluate`._")
        return "\n".join(lines) + "\n"

    lines.extend([
        "| Model | Role | Coverage | Image-Required Core (95% CI) | All Tasks (95% CI) | Standard Core | Hard Core | Avg Latency |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for m_name, m in models.items():
        ov = m["overall"]
        core = m["image_required_core"]
        sc = (m.get("by_split_image_core") or {}).get("standard", {})
        hc = (m.get("by_split_image_core") or {}).get("hard", {})
        sc_str = f"{sc['accuracy'] * 100:.1f}% ({sc['correct']}/{sc['total']})" if sc.get("total") else "—"
        hc_str = f"{hc['accuracy'] * 100:.1f}% ({hc['correct']}/{hc['total']})" if hc.get("total") else "—"
        lines.append(
            f"| `{m_name}` | {m['role']} ({m['status']}) | {m['coverage']}/{m['target_coverage']} | "
            f"**{core['accuracy'] * 100:.2f}%** [{core['ci_low'] * 100:.1f}%, {core['ci_high'] * 100:.1f}%] ({core['correct']}/{core['total']}) | "
            f"{ov['accuracy'] * 100:.2f}% [{ov['ci_low'] * 100:.1f}%, {ov['ci_high'] * 100:.1f}%] | "
            f"{sc_str} | {hc_str} | {m['avg_latency_ms']:.0f} ms |"
        )

    for m_name, m in models.items():
        lines.extend(["", f"### Breakdown for `{m_name}` ({m['coverage']} tasks)", ""])
        lines.extend(["#### By Chart Type", "", "| Chart Type | Correct / Total | Accuracy | 95% CI |", "| --- | ---: | ---: | ---: |"])
        for ct, st in m["by_chart_type"].items():
            lines.append(f"| `{ct}` | {st['correct']}/{st['total']} | {st['accuracy'] * 100:.2f}% | [{st['ci_low'] * 100:.1f}%, {st['ci_high'] * 100:.1f}%] |")

        lines.extend([
            "",
            "#### Visual Challenge Penalty Table (Newcombe 95% CI)",
            "",
            "| Challenge | With (n) | Without (n) | Penalty (pp) | 95% Diff CI | Significance |",
            "| --- | ---: | ---: | ---: | ---: | --- |",
        ])
        for row in m["challenge_penalties"]:
            w = row["with_challenge"]
            wo = row["without_challenge"]
            lines.append(
                f"| `{row['challenge']}` | {w['accuracy'] * 100:.1f}% ({w['correct']}/{w['total']}) | "
                f"{wo['accuracy'] * 100:.1f}% ({wo['correct']}/{wo['total']}) | "
                f"{row['penalty_percentage_points']:+.1f} | "
                f"[{row['diff_ci_low_pp']:+.1f}, {row['diff_ci_high_pp']:+.1f}] | {row['significance_label']} |"
            )

    comb_fms = summary.get("combined_failure_modes") or []
    if comb_fms:
        lines.extend(["", "## 4. Top Failure Modes Across All Models", ""])
        for fm in comb_fms:
            ex_ids = ", ".join(f"`{e['task_id']}` ({e['model']})" for e in fm["examples"])
            lines.append(f"- **{fm['failure_mode']}** ({fm['failure_count']} failures) — Examples: {ex_ids}")

    dis = summary.get("disagreements") or []
    if dis:
        lines.extend(["", f"## 5. Where Models Disagree ({len(dis)} documented tasks)", ""])
        for d in dis[:10]:
            pred_str = ", ".join(
                f"`{mn}`: `{pv['parsed_answer']}` ({'PASS' if pv['is_correct'] else 'FAIL'})"
                for mn, pv in d["predictions"].items()
            )
            lines.append(f"- `{d['task_id']}` ({d['split']}, {d['chart_type']} / {d['question_type']}) — Ref: `{d['reference_answer']}` | {pred_str}")

    return "\n".join(lines) + "\n"
