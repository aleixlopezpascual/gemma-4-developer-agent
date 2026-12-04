"""Tests for scripts/eval_agent.py offline evaluation runner."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.eval_agent import (
    evaluate_gold_patches,
    evaluate_prediction_patches,
    load_and_filter_tasks,
    main,
    parse_args,
)
from src.data import BenchmarkTask, find_default_tasks_path


def test_parse_args_defaults() -> None:
    args = parse_args([])
    assert args.tasks == find_default_tasks_path()
    assert args.repo is None
    assert args.fold is None
    assert args.limit is None
    assert args.gold is False
    assert args.predictions is None


def test_parse_args_custom() -> None:
    args = parse_args([
        "--repo", "fastapi/fastapi",
        "--fold", "2",
        "--limit", "10",
        "--gold",
    ])
    assert args.repo == "fastapi/fastapi"
    assert args.fold == 2
    assert args.limit == 10
    assert args.gold is True


def test_load_and_filter_tasks_limit() -> None:
    tasks = load_and_filter_tasks(find_default_tasks_path(), limit=5)
    assert len(tasks) == 5
    assert all(isinstance(t, BenchmarkTask) for t in tasks)


def test_load_and_filter_tasks_repo() -> None:
    tasks = load_and_filter_tasks(find_default_tasks_path(), repo="psf/requests")
    assert len(tasks) == 13
    assert all(t.repo == "psf/requests" for t in tasks)


def test_load_and_filter_tasks_fold() -> None:
    tasks_fold0 = load_and_filter_tasks(find_default_tasks_path(), fold=0)
    assert len(tasks_fold0) > 0
    tasks_fold1 = load_and_filter_tasks(find_default_tasks_path(), fold=1)
    assert len(tasks_fold1) > 0
    # Folds must be disjoint
    ids0 = {t.instance_id for t in tasks_fold0}
    ids1 = {t.instance_id for t in tasks_fold1}
    assert ids0.isdisjoint(ids1)


def test_evaluate_gold_patches() -> None:
    tasks = load_and_filter_tasks(find_default_tasks_path(), limit=5)
    summary, stats = evaluate_gold_patches(tasks)
    assert summary.total_count == 5
    assert summary.resolved_count == 5
    assert summary.resolution_rate == 1.0
    assert stats["total_patches"] == 5
    assert stats["avg_lines_added"] >= 0


def test_evaluate_prediction_patches_json(tmp_path: Path) -> None:
    tasks = load_and_filter_tasks(find_default_tasks_path(), limit=3)
    pred_path = tmp_path / "preds.json"

    # Make task 0 resolved, task 1 empty, task 2 only modifying protected test file
    preds = {
        tasks[0].instance_id: "diff --git a/app.py b/app.py\n+x = 1\n",
        tasks[1].instance_id: "",
        tasks[2].instance_id: "diff --git a/tests/test_x.py b/tests/test_x.py\n+assert True\n",
    }
    pred_path.write_text(json.dumps(preds), encoding="utf-8")

    summary, stats = evaluate_prediction_patches(tasks, pred_path)
    assert summary.total_count == 3
    assert summary.resolved_count == 1
    assert pytest.approx(summary.resolution_rate, 0.001) == 1.0 / 3.0


def test_main_cli_gold_smoke() -> None:
    exit_code = main(["--gold", "--limit", "3"])
    assert exit_code == 0
