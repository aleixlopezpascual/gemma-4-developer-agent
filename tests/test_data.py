"""Unit tests for data loading and preprocessing functions."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.data import (
    BenchmarkTask,
    create_stratified_folds,
    filter_tasks_by_repo,
    find_default_tasks_path,
    load_tasks,
)


class TestDataLoading:
    """Tests for loading tasks from tasks.jsonl."""

    def test_default_path_exists(self) -> None:
        """Finds default tasks.jsonl file."""
        path = find_default_tasks_path()
        assert path.exists()

    def test_load_tasks_count_and_schema(self) -> None:
        """Loads all 129 tasks and validates schema."""
        tasks = load_tasks()
        assert len(tasks) == 129

        first = tasks[0]
        assert isinstance(first, BenchmarkTask)
        assert first.instance_id != ""
        assert first.repo in ["fastapi/fastapi", "Textualize/rich", "psf/requests", "encode/httpx"]
        assert len(first.base_commit) == 40
        assert len(first.problem_statement) > 0

    def test_filter_by_repo(self) -> None:
        """Correctly isolates tasks by repository."""
        tasks = load_tasks()
        fastapi_tasks = filter_tasks_by_repo(tasks, "fastapi/fastapi")
        rich_tasks = filter_tasks_by_repo(tasks, "Textualize/rich")
        requests_tasks = filter_tasks_by_repo(tasks, "psf/requests")
        httpx_tasks = filter_tasks_by_repo(tasks, "encode/httpx")

        assert len(fastapi_tasks) == 67
        assert len(rich_tasks) == 48
        assert len(requests_tasks) == 13
        assert len(httpx_tasks) == 1

    def test_create_stratified_folds(self) -> None:
        """Creates 5 stratified cross-validation folds."""
        tasks = load_tasks()
        df = pd.DataFrame([{"instance_id": t.instance_id, "repo": t.repo} for t in tasks])
        folded_df = create_stratified_folds(df, n_splits=5, seed=42)

        assert "fold" in folded_df.columns
        assert set(folded_df["fold"].unique()) == {0, 1, 2, 3, 4}
        # Check that fastapi is distributed across all 5 folds
        fastapi_folds = folded_df[folded_df["repo"] == "fastapi/fastapi"]["fold"].value_counts()
        assert len(fastapi_folds) == 5
