"""Data loading and preprocessing utilities for benchmark tasks."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class BenchmarkTask:
    """Benchmark task instance representing an issue to be solved."""

    instance_id: str
    repo: str
    base_commit: str
    problem_statement: str
    hints_text: str = ""
    patch: str = ""
    test_patch: str = ""
    created_at: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BenchmarkTask:
        return cls(
            instance_id=str(data["instance_id"]),
            repo=str(data["repo"]),
            base_commit=str(data["base_commit"]),
            problem_statement=str(data.get("problem_statement", "")),
            hints_text=str(data.get("hints_text", "") or ""),
            patch=str(data.get("patch", "") or ""),
            test_patch=str(data.get("test_patch", "") or ""),
            created_at=str(data.get("created_at", "") or ""),
        )


def find_default_tasks_path() -> Path:
    """Locate tasks.jsonl across common workspace directories."""
    candidates = [
        Path("data/raw/tasks.jsonl"),
        Path("../data/raw/tasks.jsonl"),
        Path(__file__).resolve().parents[1] / "data" / "raw" / "tasks.jsonl",
    ]
    for p in candidates:
        if p.exists():
            return p.resolve()
    return candidates[0]


def load_tasks(file_path: str | Path | None = None) -> list[BenchmarkTask]:
    """Load benchmark tasks from tasks.jsonl."""
    path = Path(file_path) if file_path else find_default_tasks_path()
    if not path.exists():
        raise FileNotFoundError(f"Tasks file not found at: {path}")

    tasks: list[BenchmarkTask] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                tasks.append(BenchmarkTask.from_dict(json.loads(stripped)))
    return tasks


def get_tasks_dataframe(file_path: str | Path | None = None) -> pd.DataFrame:
    """Load benchmark tasks into a pandas DataFrame."""
    tasks = load_tasks(file_path)
    records = [
        {
            "instance_id": t.instance_id,
            "repo": t.repo,
            "base_commit": t.base_commit,
            "problem_statement": t.problem_statement,
            "hints_text": t.hints_text,
            "patch": t.patch,
            "test_patch": t.test_patch,
            "created_at": t.created_at,
        }
        for t in tasks
    ]
    return pd.DataFrame(records)


def filter_tasks_by_repo(tasks: list[BenchmarkTask], repo: str) -> list[BenchmarkTask]:
    """Filter task instances by source repository."""
    return [t for t in tasks if t.repo.lower() == repo.lower()]


def create_stratified_folds(df: pd.DataFrame, n_splits: int = 5, seed: int = 42) -> pd.DataFrame:
    """Assign stratified cross-validation folds based on repository distribution."""
    out = df.copy()
    out["fold"] = -1
    repos = out["repo"].unique()

    # Deterministic stratified split per repo
    for repo in repos:
        repo_indices = out[out["repo"] == repo].sample(frac=1.0, random_state=seed).index
        for idx_pos, df_idx in enumerate(repo_indices):
            out.loc[df_idx, "fold"] = idx_pos % n_splits

    return out
