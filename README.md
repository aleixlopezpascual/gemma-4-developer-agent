# Gemma 4 Developer Agent Workspace

Autonomous software engineering agents powered by Google's **Gemma 4** open models for the Kaggle **Gemma 4 Developer Agent Competition**.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)
[![Competition: Kaggle](https://img.shields.io/badge/Kaggle-Gemma%204%20Developer%20Agent-20BEFF.svg)](https://www.kaggle.com/competitions/gemma-4-developer-agent)

---

## 1. Competition Overview

Submissions closed on December 2, 2026 at 23:59 UTC. The [competition handover](docs/HANDOVER.md) records the selected entries and the verified private standing. The [retrospective](docs/COMPETITION_RETROSPECTIVE.md) compares our results with the published solutions.

- **Host:** Google DeepMind / Google LLC
- **Competition URL:** [https://www.kaggle.com/competitions/gemma-4-developer-agent](https://www.kaggle.com/competitions/gemma-4-developer-agent)
- **Paper Track:** [https://www.kaggle.com/competitions/gemma-4-developer-agent-paper](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper)
- **Total Prize Pool:** **$110,000 USD** ($65,000 Main Track + $35,000 Paper Track + $10,000 Small Model Bonus)
- **Primary Metric:** **Resolution Rate** (SWE-bench PASS/FAIL test resolution rate on hidden test issues)
- **Hardware:** 4x NVIDIA L4 GPUs (96 GB VRAM, tensor parallel 4, max context length 32,768 tokens)
- **Official Base Models:**
  - `gemma-4-31b-it-qat-w4a16-ct` *(Starter Kit Default)*
  - `gemma-4-12b-it-qat-w4a16-ct`
  - `gemma-4-e4b-it-qat-w4a16-ct` *(Eligible for $10k Bonus)*
  - `gemma-4-e2b-it-qat-w4a16-ct` *(Eligible for $10k Bonus)*

---

## 2. Workspace Directory Structure

```text
.
├── AGENTS.md                   # Operational guidelines, CV rules, and agent standards
├── CLAUDE.md -> AGENTS.md      # Symlink for Claude / Anthropic agents
├── GEMINI.md -> AGENTS.md      # Symlink for Gemini CLI agents
├── EXPERIMENTS.md              # Master results table and standardized experiment entries
├── README.md                   # Project overview and quickstart
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git exclusions
├── docs/                       # Comprehensive competition specifications
│   ├── OVERVIEW.md             # Background, objectives, hardware, prizes, timeline
│   ├── EVALUATION.md           # Mathematical Resolution Rate formula and submission schema
│   ├── RULES.md                # Single-model rule, LoRA rules, sandboxes, allowed tools
│   └── DATA.md                 # 129 tasks.jsonl breakdown, graphs, embeddings, wheels
├── data/                       # Local data directory (ignored by git)
│   ├── raw/                    # Raw tasks.jsonl, graphs, embeddings, snapshots
│   └── processed/              # Filtered subsets and stratified folds
├── notebooks/                  # EDA and community baseline trackers
│   ├── 01_eda.ipynb            # Exploratory analysis across 129 tasks
│   └── external/
│       └── README.md           # External baseline tracking
├── src/                        # Production library
│   ├── __init__.py             # Exports primary evaluation metrics
│   ├── data.py                 # Task loading, schema parsing, stratified k-fold
│   ├── metrics.py              # Resolution Rate calculation and task scoring
│   ├── models.py               # Declarative ADK agent schemas
│   └── utils.py                # Diff sanitization (stripping test files), zip packaging
└── tests/                      # Unit test suite
    ├── __init__.py
    ├── test_data.py            # Data loading, schema validation, and fold tests
    └── test_metrics.py         # Metric calculation edge cases (perfect, zero, bounds)
```

---

## 3. Quickstart & Local Setup

### 3.1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3.2. Run Metric & Data Verification Tests

Run these checks from a source-only checkout.

```bash
python -m pytest tests/test_metrics.py tests/test_submission.py -q
```

The full suite also needs the official development dataset at `data/raw/tasks.jsonl`. See [data setup](docs/DATA.md).

```bash
python -m pytest tests/ -v
```

### 3.3. Verify Resolution Rate Locally
```python
from src.metrics import calculate_resolution_rate, evaluate_task_results, TaskResult

# Evaluate sample task results
results = [
    TaskResult(instance_id="fastapi_11194", resolved=True, repo="fastapi/fastapi"),
    TaskResult(instance_id="rich_3454", resolved=False, repo="Textualize/rich"),
    TaskResult(instance_id="requests_7205", resolved=True, repo="psf/requests"),
]

summary = evaluate_task_results(results)
print(f"Resolution Rate: {summary.resolution_rate:.2%}")
print("Per-Repo Rates:", summary.repo_rates)
```

The example aggregates task outcomes supplied by a verifier. `scripts/eval_agent.py` counts non-empty candidate patches after filtering. Use the competition verifier in an isolated environment to apply untrusted patches and measure the official Resolution Rate. Keep host files and credentials outside that environment.

### 3.4. Build the submission notebook

Run `python3 scripts/build_submission_nb.py` to rebuild the notebook from the tracked EXP-011 template. To upload it, set `YOUR_KAGGLE_USERNAME` in `notebooks/submission_kernel/kernel-metadata.json` to your own handle. Authenticate with the Kaggle CLI's local credential store. Keep credentials out of prompts, notebooks, and ZIP files, and inspect the archive before uploading it. The optional `scripts/auto_submit_on_reset.py` helper requires an explicit `--submit` flag and makes at most one submission attempt.

---

## 4. Key Rules & Constraints

1. **Single Base Model Rule:** All agents in a submission must declare the exact same base model from the 4 allowed quantized Gemma 4 variants.
2. **LoRA Adapters:** Multiple LoRA adapters can be attached across sub-agents (`adapters/<name>/adapter_model.safetensors`). Total unpacked archive size must not exceed **3 GiB**.
3. **Declarative YAML Only:** Submissions are compiled via `adk-submission` without executing arbitrary competitor Python code.
4. **Template Tool Set:** The submission uses `run_command`, `submit_patch`, `get_status`, `read_file`, `edit_file`, and `write_file`.
5. **Anti-Tampering:** Any diff edits touching protected test files (`test_*.py`, `tests/`) or runner configurations (`conftest.py`, `pytest.ini`, `pyproject.toml`) are forcefully stripped before grading.

## License

The original code and documentation in this repository are licensed under [Apache License 2.0](LICENSE). Gemma model weights, Kaggle datasets, and linked third-party materials are governed by their respective terms.
