# Evaluation Criteria & Scoring Protocol

## 1. Official Metric: Resolution Rate

The competition is evaluated using the **Resolution Rate**, benchmarked similarly to [SWE-bench](https://www.swebench.com/SWE-bench/). Submissions are scored on a strict PASS/FAIL basis per benchmark issue.

### 1.1. Mathematical Formula

Let $N$ denote the total number of benchmark task instances in the evaluation split (e.g., $N = 58$ for the Public Leaderboard, and $M$ for the hidden Private Leaderboard). For each task instance $i \in \{1, 2, \dots, N\}$, let $\text{resolved}_i \in \{0, 1\}$ indicate whether the agent's patch successfully resolved the task.

$$\text{Resolution Rate} = \frac{1}{N} \sum_{i=1}^N \text{resolved}_i \in [0.0, 1.0]$$

Expressed as a percentage:

$$\text{Resolution Rate (\%)} = \left( \frac{1}{N} \sum_{i=1}^N \text{resolved}_i \right) \times 100\%$$

---

## 2. Formal Resolution Criterion ($\text{resolved}_i = 1$)

A benchmark task instance $i$ is graded **$\text{resolved}_i = 1$** (PASS) if and only if **all** of the following deterministic evaluation gates succeed in the hermetic verification sandbox (Container B):

1. **Non-Empty Patch:** The agent produced a non-empty unified git diff patch $\Delta_i$ (`agent_patch != ""`).
2. **Anti-Tampering File Stripping:** Any diff hunks modifying protected test files (`test_*.py`, `*_test.py`, or `.py` files under `tests/`, `test/`, `testing/`) or test runner configuration files (`conftest.py`, `pytest.ini`, `pyproject.toml`, `tox.ini`, `setup.cfg`) are automatically stripped.
3. **Clean Patch Application:** The verifier tries standard application, path normalization, alternate prefixes, and a fallback patch tool inside the sandbox. The stripped patch must apply to the snapshot at `base_commit`. If every attempt fails, $\text{resolved}_i = 0$. Use the isolated verifier for untrusted patches and keep host files and credentials outside it.
4. **Clean Baseline Test Reset:** The repository's test files and runner hooks are forcefully reset to `eval_baseline` (`HEAD`).
5. **Application of Evaluation Tests:** The task's secret verification tests $\text{test\_patch}_i$ are applied to the repository.
6. **Hermetic Test Suite Execution:** The verification test runner executes:
   ```bash
   PYTHONSAFEPATH=1 PYTHONNOUSERSITE=1 python3 -s -m pytest <pytest_targets> \
     --junitxml=/tmp/_swegemma_junit_<id>.xml \
     -p no:anyio -o timeout=0 -o python_classes="Test* *Test" -q
   ```
7. **JUnit XML Report Validation:**
   - Process exit code is exactly zero (`test_res.exit_code == 0`).
   - JUnit XML exists and parses without schema errors.
   - $\text{passed\_tests} > 0$.
   - $\text{failures} == 0$.
   - $\text{errors} == 0$.
   - Every required test node (`FAIL_TO_PASS`, `PASS_TO_PASS`, or test functions extracted from `test_patch`) explicitly passed without being skipped.

If any of the above conditions fails, the task is marked **$\text{resolved}_i = 0$** (FAIL).

---

## 3. Two-Phase Evaluation Lifecycle

```
+-----------------------------------------------------------------------------------+
| Stage 1: Competitor Upload (submission.zip)                                        |
| Unpacked into /kaggle/working/submission/ (YAML configs + LoRA adapters)          |
+-----------------------------------------+-----------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| Phase 1: Container A - Agent Execution Sandbox                                    |
| - Offline air-gapped container (4GB RAM, 2 vCPUs)                                 |
| - Base snapshot at base_commit (zero future git history)                          |
| - Editable install + cached wheels + pre-built pytest.ini/conftest.py             |
| - Agent executes tools (run_command, read_file, edit_file, etc.)                  |
| - submit_patch() stages git add -N . && git diff HEAD                             |
| - Output: submission.parquet [id, prediction]                                     |
+-----------------------------------------+-----------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
| Phase 2: Container B - Verification Sandbox (scripts/metric.py)                  |
| - Fresh container at base_commit                                                  |
| - Strip test/config files from agent_patch                                        |
| - Apply agent_patch (4-pass resilient git apply)                                  |
| - Apply task.test_patch                                                           |
| - Run hermetic pytest with JUnit XML output                                       |
| - Metric Output: Overall Resolution Rate [0.0, 1.0]                               |
+-----------------------------------------------------------------------------------+
```

---

## 4. Submission Artifact Specifications

### 4.1. Stage 1 Submission Archive (`submission.zip`)

Competitors upload a single zip archive containing declarative agent configurations. The archive must unpack into the root layout:

```text
submission.zip
├── agent.yaml                  # REQUIRED: Root agent config (declaring base model and tools)
├── eval_config.yaml            # Optional: Per-task budgets (timeout_seconds, max_tool_calls)
├── configs/
│   └── sampling.yaml           # Optional: Generation parameters loaded via !include
├── prompts/
│   ├── system.md               # Optional: System prompt loaded via !include
│   └── analyzer.md
├── sub_agents/
│   └── code_analyzer.yaml      # Optional: Sub-agent or AgentTool YAML configurations
├── adapters/                   # Optional: Fine-tuned PEFT LoRA adapters
│   ├── main_lora/
│   │   ├── adapter_config.json
│   │   └── adapter_model.safetensors
│   └── tool_lora/
│       ├── adapter_config.json
│       └── adapter_model.safetensors
└── skills/                     # Optional: Custom skill packages with SKILL.md
    └── repo_navigation/
        ├── SKILL.md
        ├── scripts/
        └── resources/
```

- **Hard Archive Constraint:** Maximum total unpacked size $< 3\text{ GiB}$ ($3,221,225,472$ bytes), including all `adapters/` weights.
- **Allowed File Extensions:** `.yaml`, `.yml`, `.md`, `.txt`, `.py` (skills only), `.json` (adapter config), `.safetensors`. Binary weights (`.bin`, `.pt`, `.pth`) are strictly rejected.

### 4.2. Generated Prediction Parquet (`submission.parquet`)

Stage 1 inference processes `tasks.jsonl` and writes `/kaggle/working/submission.parquet`.

| Column | Data Type | Nullable | Description |
| :--- | :--- | :--- | :--- |
| `id` | `string` | No | Task instance identifier matching `instance_id` in `tasks.jsonl` (e.g. `fastapi_11194`, `rich_3454`). |
| `prediction` | `string` | No | Unified `git diff` patch generated by the agent relative to `base_commit`. If no changes were made, `""` or `"NO_PATCH"`. |

### 4.3. Sample Row Structure

```text
+-------------------+-----------------------------------------------------------------------+
| id                | prediction                                                            |
+-------------------+-----------------------------------------------------------------------+
| fastapi_11194     | diff --git a/fastapi/routing.py b/fastapi/routing.py                  |
|                   | index d1b89ef..2e9a3c1 100644                                         |
|                   | --- a/fastapi/routing.py                                              |
|                   | +++ b/fastapi/routing.py                                              |
|                   | @@ -142,6 +142,8 @@ def get_request_handler(...) -> Callable:          |
|                   | +    if response_field is not None:                                   |
|                   | +        content = _prepare_response_content(content, response_field)  |
|                   |      return content                                                   |
+-------------------+-----------------------------------------------------------------------+
| rich_3454         | NO_PATCH                                                              |
+-------------------+-----------------------------------------------------------------------+
| requests_7205     | diff --git a/requests/models.py b/requests/models.py                  |
|                   | --- a/requests/models.py                                              |
|                   | +++ b/requests/models.py                                              |
|                   | @@ -820,3 +820,5 @@ class Response:                                   |
|                   | +        if not self.encoding:                                        |
|                   | +            self.encoding = "utf-8"                                  |
+-------------------+-----------------------------------------------------------------------+
```

---

## 5. Local Metric Calculation & Offline Validation

The exact scoring metric is implemented in `src/metrics.py`. To compute local Resolution Rate across validation tasks:

```python
from src.metrics import calculate_resolution_rate, evaluate_task_results, TaskResult

# Example evaluation results
results = [
    TaskResult(instance_id="fastapi_11194", resolved=True, repo="fastapi/fastapi"),
    TaskResult(instance_id="rich_3454", resolved=False, repo="Textualize/rich"),
    TaskResult(instance_id="requests_7205", resolved=True, repo="psf/requests"),
]

summary = evaluate_task_results(results)
print(f"Overall Resolution Rate: {summary.resolution_rate:.4f} ({summary.resolved_count}/{summary.total_count})")
print("Per-Repo Resolution Rates:", summary.repo_rates)
```
