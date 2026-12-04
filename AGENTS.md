# Agent Guidelines & Operational Protocols

Welcome to the **Gemma 4 Developer Agent** repository. This document defines the engineering standards, architecture, cross-validation rules, metric formulas, and experiment tracking policies for all autonomous agents and human engineers working in this workspace.

---

## 1. Repository Architecture & Layout

```text
gemma-4-developer-agent/
├── AGENTS.md                   # Core operational guidelines and agent standards
├── CLAUDE.md -> AGENTS.md      # Symlink for Claude / Anthropic agents
├── GEMINI.md -> AGENTS.md      # Symlink for Gemini CLI agents
├── EXPERIMENTS.md              # Master experiment results ledger and log
├── README.md                   # Project overview, quickstart, and environment setup
├── requirements.txt            # Python dependencies (pydantic, yaml, pytest, etc.)
├── .gitignore                  # Strict exclusions (data/, weights, env, caches)
├── docs/                       # Permanent competition intelligence & specifications
│   ├── OVERVIEW.md             # Background, objectives, prizes ($110k), timeline
│   ├── EVALUATION.md           # Resolution Rate metric formula, 2-phase lifecycle, schemas
│   ├── RULES.md                # Single-model rule, LoRA rules, sandboxes, allowed tools
│   └── DATA.md                 # 129 tasks.jsonl breakdown, graphs, embeddings, wheels
├── data/                       # Local data directory (IGNORED in git)
│   ├── raw/                    # Raw tasks.jsonl, graphs, embeddings, snapshots
│   └── processed/              # Filtered subsets, folds, and intermediate representations
├── notebooks/                  # Exploratory analysis & baseline demonstrations
│   ├── 01_eda.ipynb            # Repository distributions, patch sizes, CV splits
│   └── external/
│       └── README.md           # Community baselines and public notebook citations
├── src/                        # Production library code
│   ├── __init__.py             # Exports primary evaluation metrics and models
│   ├── data.py                 # Task loading, schema parsing, stratified k-fold
│   ├── metrics.py              # Resolution Rate calculation and task scoring
│   ├── models.py               # Declarative ADK agent and eval budget schemas
│   └── utils.py                # Diff sanitization (stripping test files), zip packaging
└── tests/                      # Pytest verification suite
    ├── __init__.py
    ├── test_data.py            # Data loading, schema validation, and fold tests
    └── test_metrics.py         # Resolution Rate edge cases (perfect, zero, bounds)
```

---

## 2. The Local Validation Gate & Leaderboard Variance Realities

1. **The Public Leaderboard Variance Truth (Topic 757588):**
   - Public LB evaluates **exactly 58 tasks** ($\Delta = 1/58 \approx 0.0172$).
   - Run-to-run Poisson noise standard deviation across identical submissions is **1.5 to 3 tasks** ($\pm 0.034$ to $\pm 0.052$). Resubmissions of public 0.24 score 0.17 on different seeds.
   - Never iterate on public LB fluctuations alone. Every agent change, prompt refinement, or LoRA adapter must be validated locally against the 129 development tasks.
2. **Cross-Validation Scheme:**
   - Use **5-fold Stratified Cross-Validation** partitioned on `repo` (`fastapi/fastapi`, `Textualize/rich`, `psf/requests`, `encode/httpx`) using `src.data.create_stratified_folds`.
   - Never evaluate on training tasks without fold isolation.
3. **Hermetic Test File Invariant:**
   - Agents must never modify test files (`tests/`, `test_*.py`) or test runner hooks (`conftest.py`, `pytest.ini`, `pyproject.toml`).
   - The competition harness forcefully strips all edits to protected test and runner files prior to Phase 2 grading.

---

## 3. Evaluation Metric Rules

### 3.1. Primary Metric: Resolution Rate
The primary target metric is the exact **Resolution Rate**:

$$\text{Resolution Rate} = \frac{1}{N} \sum_{i=1}^N \text{resolved}_i \in [0.0, 1.0]$$

A task is $\text{resolved}_i = 1$ if and only if:
1. The agent generates a non-empty patch (`agent_patch != ""`).
2. The patch applies cleanly via the 4-pass resilient git apply engine.
3. Hidden evaluation tests (`test_patch`) pass hermetically with `pytest` exit code `0`.
4. The JUnit XML report confirms `passed_tests > 0`, `failures == 0`, `errors == 0`, and all target test nodes passed.

All local experiments must report Resolution Rate computed via `src.metrics.calculate_resolution_rate`.

### 3.2. Diagnostic Secondary Metrics
In addition to the primary Resolution Rate, agents should record:
- **Patch Generation Rate:** Percentage of tasks where the agent emitted a non-empty unified diff.
- **Average Tool Calls per Task:** Efficiency metric ($1 \le \text{calls} \le 50$).
- **Context Truncation Rate:** Frequency of unclosed `<|tool_call>` tags caused by hitting `max_output_tokens`.

---

## 4. Submission & Harness Constraints

All submissions must conform to the competition specifications:

1. **Single Base Model Rule:**
   All agents and subagents must declare the exact same base model from `ALLOWED_BASE_MODELS`:
   - `gemma-4-31b-it-qat-w4a16-ct` *(Recommended default — 12B/E4B suffer from verbosity/accuracy deficits on Kaggle)*
   - `gemma-4-12b-it-qat-w4a16-ct`
   - `gemma-4-e4b-it-qat-w4a16-ct` *(Eligible for $10k small model prize)*
   - `gemma-4-e2b-it-qat-w4a16-ct` *(Eligible for $10k small model prize)*
2. **LoRA Adapters:**
   - Saved under `adapters/<name>/` as `adapter_model.safetensors` and `adapter_config.json`.
   - Total uncompressed submission size must remain **$< 3\text{ GiB}$**.
   - Note: LoRAs on quantized base models increase decode latency by 2-3x; verify throughput before submitting.
3. **Declarative YAML Only:**
   - Compiled via `adk-submission`. No custom `agent.py` or dynamic `importlib` scripts.
4. **Tool Selection: The 6-Scalar Tool Standard:**
   - While 9 tools exist on the host, submissions **must restrict `agent.yaml` to the 6 scalar-argument tools**:
     `run_command`, `submit_patch`, `get_status`, `read_file`, `edit_file`, `write_file`.
   - Limit the agent to scalar tools to avoid a known parser reliability issue with array-valued graph calls.
   - Banning AST graph tools also saves ~420 system tokens per turn and prevents the agent from burning calls on empty semantic searches.
5. **Context Window Ceiling & Budget Calibration:**
   - Bounded by 4x L4 GPU vLLM `max_model_len = 32768`.
   - Use `max_output_tokens: 8192` with `thinking_budget: 4096` to preserve up to 24,576 tokens of prompt history without triggering vLLM context length rejections.
   - Enforce `max_time_minutes: 8`, `max_tool_calls: 28`, `timeout_seconds: 240` in `eval_config.yaml` to prevent 12-hour global timeout exhaustion across ~120 test tasks.

---

## 5. Experiment Logging Policies

1. **Log Every Hypothesis in `EXPERIMENTS.md`:**
   Every iteration must be documented in `EXPERIMENTS.md` under the Master Results Table before making submissions.
2. **Reproducibility Mandate:**
   Every experiment entry must link to its exact git commit SHA, base model variant, LoRA adapter configuration, and local CV score.
3. **Decision Criteria:**
   - **PROMOTE:** Local CV Resolution Rate strictly improves without regressions on any repository sub-category.
   - **REJECT:** Local CV degrades or increases tool-call timeout rates.
   - **EXPLORE:** Inconclusive result requiring further hyperparameter tuning or ablation.
