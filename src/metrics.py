"""Evaluation metrics and scoring functions for developer agent tasks."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Sequence

import pandas as pd


@dataclass(frozen=True)
class TaskResult:
    """Individual task evaluation result."""

    instance_id: str
    resolved: bool
    repo: str = "unknown"
    error: str | None = None
    patch_size: int = 0


@dataclass(frozen=True)
class EvaluationSummary:
    """Summary of benchmark evaluation run."""

    resolution_rate: float
    resolved_count: int
    total_count: int
    repo_rates: dict[str, float] = field(default_factory=dict)
    repo_counts: dict[str, tuple[int, int]] = field(default_factory=dict)


def _extract_resolved_flags(results: Any) -> list[bool]:
    """Helper to extract boolean resolution flags from diverse container formats."""
    if isinstance(results, pd.DataFrame):
        target_col = None
        for col in ["resolved", "score", "is_resolved", "prediction_resolved"]:
            if col in results.columns:
                target_col = col
                break
        if target_col is None:
            raise KeyError("DataFrame must contain a 'resolved' or 'score' column")
        return [bool(x) for x in results[target_col]]

    flags: list[bool] = []
    if isinstance(results, Sequence):
        for item in results:
            if isinstance(item, TaskResult):
                flags.append(item.resolved)
            elif isinstance(item, dict):
                val = item.get("resolved", item.get("score", False))
                flags.append(bool(val))
            elif isinstance(item, (bool, int, float)):
                flags.append(bool(item))
            else:
                raise TypeError(f"Unsupported result item type: {type(item)}")
        return flags

    raise TypeError(f"Expected sequence or DataFrame, got {type(results)}")


def calculate_resolution_rate(results: Any, allow_empty: bool = False) -> float:
    """Calculate the exact Resolution Rate: fraction of resolved tasks in [0.0, 1.0].

    Formula:
        Resolution Rate = (1 / N) * sum(resolved_i)
    """
    flags = _extract_resolved_flags(results)
    if not flags:
        if allow_empty:
            return 0.0
        raise ValueError("Cannot calculate resolution rate for an empty results collection")

    score = sum(1 for f in flags if f) / len(flags)
    return float(max(0.0, min(1.0, score)))


def evaluate_task_results(results: Sequence[TaskResult | dict[str, Any]] | pd.DataFrame) -> EvaluationSummary:
    """Compute overall and per-repository resolution rates across benchmark tasks."""
    parsed: list[TaskResult] = []

    if isinstance(results, pd.DataFrame):
        for _, row in results.iterrows():
            parsed.append(
                TaskResult(
                    instance_id=str(row.get("instance_id", row.get("id", ""))),
                    resolved=bool(row.get("resolved", row.get("score", False))),
                    repo=str(row.get("repo", "unknown")),
                    error=row.get("error"),
                    patch_size=int(row.get("patch_size", 0) or 0),
                )
            )
    else:
        for item in results:
            if isinstance(item, TaskResult):
                parsed.append(item)
            elif isinstance(item, dict):
                parsed.append(
                    TaskResult(
                        instance_id=str(item.get("instance_id", item.get("id", ""))),
                        resolved=bool(item.get("resolved", item.get("score", False))),
                        repo=str(item.get("repo", "unknown")),
                        error=item.get("error"),
                        patch_size=int(item.get("patch_size", 0) or 0),
                    )
                )

    if not parsed:
        return EvaluationSummary(resolution_rate=0.0, resolved_count=0, total_count=0)

    total_count = len(parsed)
    resolved_count = sum(1 for t in parsed if t.resolved)
    overall_rate = resolved_count / total_count

    # Per-repo breakdown
    repo_buckets: dict[str, list[bool]] = {}
    for t in parsed:
        repo_buckets.setdefault(t.repo, []).append(t.resolved)

    repo_rates: dict[str, float] = {}
    repo_counts: dict[str, tuple[int, int]] = {}
    for repo, flags in repo_buckets.items():
        res_cnt = sum(1 for f in flags if f)
        tot_cnt = len(flags)
        repo_rates[repo] = res_cnt / tot_cnt if tot_cnt > 0 else 0.0
        repo_counts[repo] = (res_cnt, tot_cnt)

    return EvaluationSummary(
        resolution_rate=float(overall_rate),
        resolved_count=resolved_count,
        total_count=total_count,
        repo_rates=repo_rates,
        repo_counts=repo_counts,
    )
