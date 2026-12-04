"""Unit tests for Resolution Rate evaluation metric and task scoring."""

from __future__ import annotations

import pandas as pd
import pytest

from src.metrics import (
    EvaluationSummary,
    TaskResult,
    calculate_resolution_rate,
    evaluate_task_results,
)


class TestCalculateResolutionRate:
    """Tests for calculate_resolution_rate against edge cases."""

    def test_perfect_score(self) -> None:
        """All tasks resolved returns 1.0."""
        results = [
            TaskResult(instance_id="t1", resolved=True),
            TaskResult(instance_id="t2", resolved=True),
            TaskResult(instance_id="t3", resolved=True),
        ]
        score = calculate_resolution_rate(results)
        assert score == 1.0

    def test_zero_score(self) -> None:
        """Zero tasks resolved returns 0.0."""
        results = [
            TaskResult(instance_id="t1", resolved=False),
            TaskResult(instance_id="t2", resolved=False),
            TaskResult(instance_id="t3", resolved=False),
        ]
        score = calculate_resolution_rate(results)
        assert score == 0.0

    def test_fractional_resolution_rate(self) -> None:
        """Mixed tasks return exact ratio."""
        results = [
            TaskResult(instance_id="t1", resolved=True),
            TaskResult(instance_id="t2", resolved=False),
            TaskResult(instance_id="t3", resolved=True),
            TaskResult(instance_id="t4", resolved=False),
        ]
        score = calculate_resolution_rate(results)
        assert score == 0.5

    def test_single_task_edge_cases(self) -> None:
        """Single element returns 1.0 or 0.0."""
        assert calculate_resolution_rate([TaskResult(instance_id="t1", resolved=True)]) == 1.0
        assert calculate_resolution_rate([TaskResult(instance_id="t1", resolved=False)]) == 0.0

    def test_empty_results_raises_by_default(self) -> None:
        """Empty input raises ValueError when allow_empty is False."""
        with pytest.raises(ValueError, match="Cannot calculate resolution rate for an empty"):
            calculate_resolution_rate([])

    def test_empty_results_with_allow_empty(self) -> None:
        """Empty input returns 0.0 when allow_empty is True."""
        assert calculate_resolution_rate([], allow_empty=True) == 0.0

    def test_bounds_guarantee(self) -> None:
        """Resolution rate is strictly bounded in [0.0, 1.0]."""
        for count in [1, 5, 58, 129]:
            results = [TaskResult(instance_id=f"t{i}", resolved=(i % 2 == 0)) for i in range(count)]
            score = calculate_resolution_rate(results)
            assert 0.0 <= score <= 1.0

    def test_dict_inputs(self) -> None:
        """Accepts dictionaries with 'resolved' or 'score' keys."""
        dict_results = [
            {"instance_id": "fastapi_1", "resolved": True},
            {"instance_id": "rich_1", "resolved": False},
            {"instance_id": "requests_1", "score": 1},
        ]
        assert pytest.approx(calculate_resolution_rate(dict_results), rel=1e-4) == 2 / 3

    def test_dataframe_input(self) -> None:
        """Accepts pandas DataFrame with resolved column."""
        df = pd.DataFrame(
            {
                "instance_id": ["t1", "t2", "t3", "t4", "t5"],
                "resolved": [True, True, False, False, True],
            }
        )
        assert calculate_resolution_rate(df) == 0.6


class TestEvaluateTaskResults:
    """Tests for evaluate_task_results aggregate summary and per-repo rates."""

    def test_summary_and_repo_breakdown(self) -> None:
        """Computes correct overall and per-repository breakdown."""
        results = [
            TaskResult(instance_id="f1", resolved=True, repo="fastapi/fastapi"),
            TaskResult(instance_id="f2", resolved=True, repo="fastapi/fastapi"),
            TaskResult(instance_id="r1", resolved=False, repo="Textualize/rich"),
            TaskResult(instance_id="req1", resolved=True, repo="psf/requests"),
        ]
        summary = evaluate_task_results(results)

        assert isinstance(summary, EvaluationSummary)
        assert summary.total_count == 4
        assert summary.resolved_count == 3
        assert summary.resolution_rate == 0.75
        assert summary.repo_rates["fastapi/fastapi"] == 1.0
        assert summary.repo_rates["Textualize/rich"] == 0.0
        assert summary.repo_rates["psf/requests"] == 1.0
        assert summary.repo_counts["fastapi/fastapi"] == (2, 2)
        assert summary.repo_counts["Textualize/rich"] == (0, 1)

    def test_empty_evaluate_task_results(self) -> None:
        """Empty input returns zeroed summary."""
        summary = evaluate_task_results([])
        assert summary.total_count == 0
        assert summary.resolved_count == 0
        assert summary.resolution_rate == 0.0
        assert summary.repo_rates == {}
