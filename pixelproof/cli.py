"""Command-line interface for PixelProof: generate | validate | evaluate | report | serve | all."""

from __future__ import annotations

import argparse
import sys

import uvicorn

from pixelproof.config import get_config
from pixelproof.constants import (
    DEFAULT_MASTER_SEED,
    DEFAULT_SECONDARY_SUBSET_SIZE,
    DEFAULT_TARGET_TASKS,
    HARD_MASTER_SEED,
    HARD_SPLIT_TARGET_TASKS,
)
from pixelproof.evaluation.runner import run_evaluation_pipeline
from pixelproof.evaluation.stats import generate_summary_and_report
from pixelproof.validation.pipeline import (
    generate_hard_split,
    generate_verified_dataset,
    validate_existing_dataset,
)


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="pixelproof",
        description="PixelProof: Synthetic charts. Provable answers. Real model failures.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_gen = sub.add_parser("generate", help="Generate deterministic verified chart dataset.")
    p_gen.add_argument("--seed", type=int, default=DEFAULT_MASTER_SEED)
    p_gen.add_argument("--count", type=int, default=DEFAULT_TARGET_TASKS)
    p_gen.add_argument("--hard-only", action="store_true", help="Generate only the hard split preserving standard tasks.")

    sub.add_parser("validate", help="Re-validate tasks and PNGs on disk.")

    p_eval = sub.add_parser("evaluate", help="Run resumable model evaluation.")
    p_eval.add_argument("--mock", action="store_true", help="Use deterministic MockAdapter (offline).")
    p_eval.add_argument("--secondary-limit", type=int, default=DEFAULT_SECONDARY_SUBSET_SIZE)
    p_eval.add_argument("--max-tasks", type=int, default=None)

    sub.add_parser("report", help="Generate data/results/summary.json and docs/RESULTS.md.")

    p_serve = sub.add_parser("serve", help="Start FastAPI server serving API and built frontend.")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    p_all = sub.add_parser("all", help="Run generate -> validate -> evaluate -> report.")
    p_all.add_argument("--seed", type=int, default=DEFAULT_MASTER_SEED)
    p_all.add_argument("--count", type=int, default=DEFAULT_TARGET_TASKS)
    p_all.add_argument("--mock", action="store_true", help="Use deterministic MockAdapter (offline).")
    p_all.add_argument("--secondary-limit", type=int, default=DEFAULT_SECONDARY_SUBSET_SIZE)
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)
    cfg = get_config()

    if args.command == "generate":
        if args.hard_only:
            hard_seed = HARD_MASTER_SEED if args.seed == DEFAULT_MASTER_SEED else args.seed
            hard_cnt = HARD_SPLIT_TARGET_TASKS if args.count == DEFAULT_TARGET_TASKS else args.count
            tasks, rep = generate_hard_split(cfg, master_seed=hard_seed, target_count=hard_cnt)
        else:
            tasks, rep = generate_verified_dataset(cfg, master_seed=args.seed, target_count=args.count)
        print(
            f"Generated {len(tasks)} verified tasks (dropped={rep.total_dropped}, "
            f"drop_rate={rep.drop_rate * 100:.2f}%, mean_px_err={rep.mean_pixel_error_ratio * 100:.3f}%)."
        )
        return 0

    if args.command == "validate":
        rep = validate_existing_dataset(cfg)
        print(
            f"Validated {rep.total_accepted} tasks: "
            f"render_fidelity={rep.pass_rates_by_check['render_fidelity'] * 100:.2f}%, "
            f"mean_px_err={rep.mean_pixel_error_ratio * 100:.3f}%."
        )
        return 0

    if args.command == "evaluate":
        meta = run_evaluation_pipeline(
            cfg,
            use_mock=args.mock,
            secondary_limit=args.secondary_limit,
            max_tasks=args.max_tasks,
        )
        print(f"Evaluation status: {meta['status']}")
        return 0

    if args.command == "report":
        summary = generate_summary_and_report(cfg)
        print(f"Wrote summary.json and docs/RESULTS.md (status={summary['evaluation_status']}).")
        return 0

    if args.command == "serve":
        uvicorn.run("pixelproof.api.app:create_app", factory=True, host=args.host, port=args.port)
        return 0

    if args.command == "all":
        tasks, rep = generate_verified_dataset(cfg, master_seed=args.seed, target_count=args.count)
        print(f"[1/4] Generated {len(tasks)} verified tasks (drop_rate={rep.drop_rate * 100:.2f}%).")
        val_rep = validate_existing_dataset(cfg)
        print(f"[2/4] Validated {val_rep.total_accepted} tasks (all_deterministic={val_rep.pass_rates_by_check['all_deterministic'] * 100:.2f}%).")
        meta = run_evaluation_pipeline(cfg, use_mock=args.mock, secondary_limit=args.secondary_limit)
        print(f"[3/4] Evaluation finished with status={meta['status']}.")
        summary = generate_summary_and_report(cfg)
        print(f"[4/4] Report written (models={list(summary['models'].keys())}).")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
