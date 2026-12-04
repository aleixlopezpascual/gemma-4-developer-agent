#!/usr/bin/env python3
"""Offline diagnostics for candidate agent patches.

Reports per-repository non-empty patch rates after protected-file filtering.
Official resolution requires applying patches and running tests in a separate verifier.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

import pandas as pd

# Add repo root to sys.path
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.data import (
    BenchmarkTask,
    create_stratified_folds,
    filter_tasks_by_repo,
    find_default_tasks_path,
    get_tasks_dataframe,
    load_tasks,
)
from src.metrics import EvaluationSummary, TaskResult, evaluate_task_results
from src.utils import count_patch_stats, strip_protected_files_from_patch


def parse_args(args: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse CLI options for the offline evaluator."""
    parser = argparse.ArgumentParser(
        description="Offline patch presence diagnostics for developer agent benchmarks.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--tasks",
        type=Path,
        default=find_default_tasks_path(),
        help="Path to tasks.jsonl benchmark dataset.",
    )
    parser.add_argument(
        "--repo",
        type=str,
        default=None,
        help="Filter tasks to a single repository (e.g. 'fastapi/fastapi', 'Textualize/rich').",
    )
    parser.add_argument(
        "--fold",
        type=int,
        choices=range(5),
        default=None,
        help="Filter tasks to a specific cross-validation fold (0 to 4).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of tasks evaluated (useful for fast smoke tests).",
    )
    parser.add_argument(
        "--gold",
        action="store_true",
        help="Run baseline benchmark using reference ground-truth gold patches.",
    )
    parser.add_argument(
        "--predictions",
        type=Path,
        default=None,
        help="Path to predictions file (.json, .jsonl, .parquet) or directory containing .patch files.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to save evaluation summary and task results as JSON.",
    )

    return parser.parse_args(args)


def load_and_filter_tasks(
    tasks_path: Path,
    repo: str | None = None,
    fold: int | None = None,
    limit: int | None = None,
) -> list[BenchmarkTask]:
    """Load benchmark tasks and apply repo, fold, and count filtering."""
    tasks = load_tasks(tasks_path)

    if repo:
        tasks = filter_tasks_by_repo(tasks, repo)

    if fold is not None:
        df = get_tasks_dataframe(tasks_path)
        folded_df = create_stratified_folds(df, n_splits=5, seed=42)
        valid_ids = set(folded_df[folded_df["fold"] == fold]["instance_id"])
        tasks = [t for t in tasks if t.instance_id in valid_ids]

    if limit is not None and limit > 0:
        tasks = tasks[:limit]

    return tasks


def _aggregate_patch_stats(patches: list[str]) -> dict[str, Any]:
    """Compute aggregate files changed, lines added, and lines deleted across patches."""
    total_patches = len(patches)
    if not total_patches:
        return {
            "total_patches": 0,
            "total_files_changed": 0,
            "total_lines_added": 0,
            "total_lines_deleted": 0,
            "avg_files_changed": 0.0,
            "avg_lines_added": 0.0,
            "avg_lines_deleted": 0.0,
        }

    total_files = 0
    total_added = 0
    total_deleted = 0

    for patch in patches:
        stats = count_patch_stats(patch)
        total_files += stats["files_changed"]
        total_added += stats["lines_added"]
        total_deleted += stats["lines_deleted"]

    return {
        "total_patches": total_patches,
        "total_files_changed": total_files,
        "total_lines_added": total_added,
        "total_lines_deleted": total_deleted,
        "avg_files_changed": round(total_files / total_patches, 2),
        "avg_lines_added": round(total_added / total_patches, 2),
        "avg_lines_deleted": round(total_deleted / total_patches, 2),
    }


def evaluate_gold_patches(tasks: list[BenchmarkTask]) -> tuple[EvaluationSummary, dict[str, Any]]:
    """Evaluate ground-truth gold patches against benchmark instances."""
    results: list[TaskResult] = []
    sanitized_patches: list[str] = []

    for task in tasks:
        stripped = strip_protected_files_from_patch(task.patch)
        is_resolved = bool(stripped.strip())
        results.append(
            TaskResult(
                instance_id=task.instance_id,
                resolved=is_resolved,
                repo=task.repo,
                patch_size=len(stripped),
            )
        )
        if is_resolved:
            sanitized_patches.append(stripped)

    summary = evaluate_task_results(results)
    stats = _aggregate_patch_stats(sanitized_patches)
    return summary, stats


def _load_predictions_map(predictions_path: Path) -> dict[str, str]:
    """Ingest predictions from JSON, JSONL, Parquet, or directory format."""
    pred_path = Path(predictions_path)
    if not pred_path.exists():
        raise FileNotFoundError(f"Predictions source not found at: {pred_path}")

    preds_map: dict[str, str] = {}

    if pred_path.is_dir():
        for patch_file in pred_path.glob("*.patch"):
            inst_id = patch_file.stem
            preds_map[inst_id] = patch_file.read_text(encoding="utf-8")
        for diff_file in pred_path.glob("*.diff"):
            inst_id = diff_file.stem
            if inst_id not in preds_map:
                preds_map[inst_id] = diff_file.read_text(encoding="utf-8")
        return preds_map

    suffix = pred_path.suffix.lower()
    if suffix == ".json":
        data = json.loads(pred_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return {str(k): str(v) for k, v in data.items()}
        elif isinstance(data, list):
            for item in data:
                iid = str(item.get("instance_id", item.get("id", "")))
                patch = str(item.get("prediction", item.get("patch", "")))
                if iid:
                    preds_map[iid] = patch
            return preds_map
        raise ValueError(f"Unsupported JSON structure in {pred_path}")

    if suffix in (".jsonl", ".ndjson"):
        with open(pred_path, "r", encoding="utf-8") as f:
            for line in f:
                stripped = line.strip()
                if stripped:
                    item = json.loads(stripped)
                    iid = str(item.get("instance_id", item.get("id", "")))
                    patch = str(item.get("prediction", item.get("patch", "")))
                    if iid:
                        preds_map[iid] = patch
        return preds_map

    if suffix in (".parquet", ".pq"):
        df = pd.read_parquet(pred_path)
        id_col = next((c for c in ["instance_id", "id"] if c in df.columns), None)
        patch_col = next((c for c in ["prediction", "patch", "model_patch"] if c in df.columns), None)
        if id_col and patch_col:
            for _, row in df.iterrows():
                preds_map[str(row[id_col])] = str(row[patch_col] or "")
            return preds_map
        raise ValueError(f"Parquet file must contain instance_id and prediction columns: {pred_path}")

    raise ValueError(f"Unrecognized prediction file format: {pred_path}")


def evaluate_prediction_patches(
    tasks: list[BenchmarkTask], predictions_path: Path
) -> tuple[EvaluationSummary, dict[str, Any]]:
    """Evaluate candidate model predictions against benchmark tasks."""
    preds_map = _load_predictions_map(predictions_path)
    results: list[TaskResult] = []
    valid_patches: list[str] = []

    for task in tasks:
        raw_patch = preds_map.get(task.instance_id, "")
        stripped = strip_protected_files_from_patch(raw_patch)
        is_resolved = bool(stripped.strip())

        results.append(
            TaskResult(
                instance_id=task.instance_id,
                resolved=is_resolved,
                repo=task.repo,
                patch_size=len(stripped),
            )
        )
        if is_resolved:
            valid_patches.append(stripped)

    summary = evaluate_task_results(results)
    stats = _aggregate_patch_stats(valid_patches)
    return summary, stats


def print_evaluation_report(
    summary: EvaluationSummary,
    stats: dict[str, Any],
    mode_label: str = "Evaluation",
) -> None:
    """Print an ASCII report of evaluation metrics."""
    res_pct = summary.resolution_rate * 100.0
    print("\n" + "=" * 78)
    print(f"  Gemma 4 Developer Agent - Offline {mode_label} Report")
    print("=" * 78)
    print(f"Tasks Evaluated : {summary.total_count}")
    print(f"Non-empty Patch Rate: {res_pct:.2f}% ({summary.resolved_count} / {summary.total_count})")
    print("-" * 78)
    print("Per-Repository Breakdown:")
    for repo, rate in sorted(summary.repo_rates.items()):
        resolved, total = summary.repo_counts[repo]
        print(f"  • {repo:<24}: {rate * 100.0:6.2f}% ({resolved:2d} / {total:2d})")
    print("-" * 78)
    print("Patch Statistics:")
    print(f"  • Non-empty Patches Generated : {stats['total_patches']} / {summary.total_count}")
    print(f"  • Average Files Changed       : {stats['avg_files_changed']}")
    print(f"  • Average Lines Added         : {stats['avg_lines_added']}")
    print(f"  • Average Lines Deleted       : {stats['avg_lines_deleted']}")
    print("=" * 78 + "\n")


def main(argv: Sequence[str] | None = None) -> int:
    """Main execution function."""
    args = parse_args(argv)

    if not args.gold and not args.predictions:
        print("Note: Neither --gold nor --predictions was specified. Defaulting to --gold evaluation benchmark.")
        args.gold = True

    try:
        tasks = load_and_filter_tasks(
            tasks_path=args.tasks,
            repo=args.repo,
            fold=args.fold,
            limit=args.limit,
        )
    except Exception as e:
        print(f"Error loading tasks: {e}", file=sys.stderr)
        return 1

    if not tasks:
        print("No tasks matched the specified filters.", file=sys.stderr)
        return 1

    mode_label = "Gold Benchmark" if args.gold else "Model Predictions"
    if args.gold or args.predictions is None:
        summary, stats = evaluate_gold_patches(tasks)
    else:
        summary, stats = evaluate_prediction_patches(tasks, args.predictions)

    print_evaluation_report(summary, stats, mode_label=mode_label)

    if args.output:
        payload = {
            "mode": mode_label,
            "metric": "non_empty_patch_rate",
            "tasks_count": summary.total_count,
            "resolved_count": summary.resolved_count,
            "resolution_rate": summary.resolution_rate,
            "repo_rates": summary.repo_rates,
            "repo_counts": {k: list(v) for k, v in summary.repo_counts.items()},
            "patch_stats": stats,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Results written to: {args.output}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
