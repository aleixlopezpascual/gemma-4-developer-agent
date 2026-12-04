"""Unit tests for submission packaging and configuration validation."""

from __future__ import annotations

from pathlib import Path
import yaml

from src.models import AgentConfig, EvalBudgetConfig, GenerateContentConfig
from src.utils import bundle_submission_zip, strip_protected_files_from_patch


class TestSubmissionValidation:
    """Verify submission template files and packaging constraints."""

    def test_submission_template_exists_and_valid(self) -> None:
        template_dir = Path("submission_template")
        assert (template_dir / "agent.yaml").exists()
        assert (template_dir / "eval_config.yaml").exists()
        assert (template_dir / "configs" / "sampling.yaml").exists()
        assert (template_dir / "prompts" / "system.md").exists()

        # Parse agent.yaml
        with open(template_dir / "agent.yaml") as f:
            content = f.read().replace("!include", "")
            agent_data = yaml.safe_load(content)

        assert agent_data["name"] == "swe_agent"
        assert agent_data["model"] == "gemma-4-31b-it-qat-w4a16-ct"

        # Parse eval_config.yaml
        with open(template_dir / "eval_config.yaml") as f:
            eval_data = yaml.safe_load(f)["evaluation"]

        assert eval_data["timeout_seconds"] in (200, 240)
        assert eval_data["max_tool_calls"] in (28, 32, 40)
        assert eval_data["max_time_minutes"] in (7, 8)

    def test_bundle_submission_zip(self, tmp_path: Path) -> None:
        template_dir = Path("submission_template")
        zip_out = tmp_path / "submission.zip"
        bundled = bundle_submission_zip(template_dir, zip_out)

        assert bundled.exists()
        assert bundled.stat().st_size > 0

    def test_strip_protected_files_from_patch(self) -> None:
        dirty_patch = """diff --git a/fastapi/routing.py b/fastapi/routing.py
--- a/fastapi/routing.py
+++ b/fastapi/routing.py
@@ -10,1 +10,2 @@
+print('fix')
diff --git a/tests/test_routing.py b/tests/test_routing.py
--- a/tests/test_routing.py
+++ b/tests/test_routing.py
@@ -1,1 +1,2 @@
+assert True
diff --git a/conftest.py b/conftest.py
--- a/conftest.py
+++ b/conftest.py
@@ -1,1 +1,2 @@
+# bypass
"""
        cleaned = strip_protected_files_from_patch(dirty_patch)
        assert "fastapi/routing.py" in cleaned
        assert "tests/test_routing.py" not in cleaned
        assert "conftest.py" not in cleaned
