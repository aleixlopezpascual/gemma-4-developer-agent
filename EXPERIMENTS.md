# Experiment Ledger & Results Log

This document tracks all hypotheses, model configurations, local cross-validation scores, and leaderboard submissions for the **Gemma 4 Developer Agent** competition.

---

## 1. Master Results Table

| Exp ID | Date | Commit | Hypothesis | CV Score | LB Score | Decision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `EXP-000` | 2026-11-10 | `init` | **Upper Bound Benchmark**: Applying ground-truth gold patches to evaluate test harness soundness. | **0.9845** (127/129) | — | **BASELINE** |
| `EXP-001` | 2026-11-10 | `init` | **Starter Kit Baseline**: Single `LlmAgent` using `gemma-4-31b-it-qat-w4a16-ct`, 9 bound tools, thinking budget 4096. | *Pending* | — | **EXPLORE** |
| `EXP-002` | 2026-11-10 | `9d61e48` | **Budget-Fit v2 with 9 Tools (Ref 58203052)**: 28 tool calls, 8 min cap. Exposed to vLLM graph-tool parser reliability issue | **0.4186** (54/129) | *Timeout* | **DIAGNOSED** |
| `EXP-003` | 2026-11-12 | `f973652` | **Experimental Prompt & Pruned Tools (Ref 58268879, 58288502, 58324906)**: Pruned array tools, added markdown code fences and hotspot lists. Resulted in tool format confusion and 0.00 score. | — | **0.00** | **REJECT** |
| `EXP-004` | 2026-11-16 | `3bd8ae7` | **Clean Public 0.24 Baseline Alignment (Ref 58426022)**: Re-aligned byte-for-byte with verified 0.24 baseline (clean prompt without code fences, full 9 tool registry). Broke out of 0.00 failure mode. | **0.4186** (54/129) | **0.1379** (8/58) | **BASELINE** |
| `EXP-005` | 2026-11-17 | `9c4bea2` | **Task Pinning & 40-Call Expansion (Ref 58464052)**: Extended tool calls from 28 to 40, pinned {problem_description} and {hints?} in system prompt against turn-15 compaction, fast single-word exit after submit. Rank improved from 4194 to 2933. | — | **0.1724** (10/58) | **PROMOTE** |
| `EXP-006` | 2026-11-18 | `df20d5b` | **Early Edit by Call 6 & /tmp/repro.py Verification (Ref 58518430)**: Enforced early edit by call 6 and /tmp/repro.py generation. Writing repro scripts from scratch caused prolonged per-task loops, exceeding the 12-hour global runtime limit. | — | *Timeout* | **REJECT** |
| `EXP-007` | 2026-11-20 | `4989a6e` | **7-Minute Safety Calibration & 32-Call Budget (Ref 58604900)**: Reduced time to 7 min and calls to 32 to guarantee finishing under the 12-hour limit. Finished cleanly with no timeout, but cutting calls from 40 to 32 cut off 2 borderline tasks (8/58 vs 10/58). | — | **0.1379** (8/58) | **EXPLORE** |

---

## 2. Standardized Experiment Entry Template

Copy and fill this template for every new experiment:

```markdown
## [EXP-XXX] <Experiment Title>

- **Date:** YYYY-MM-DD
- **Git Commit SHA:** `<commit_hash>`
- **Author:** `<name_or_agent>`
- **Decision:** `[PROMOTE | REJECT | EXPLORE]`

### 1. Hypothesis & Motivation
- **Hypothesis:** <Clear statement of what change was made and why it should improve the Resolution Rate.>
- **Target Bottleneck:** <E.g. Tool call truncation, patch syntax errors, context exhaustion, failure to locate root cause.>

### 2. Architecture & Configuration
- **Base Model:** `gemma-4-31b-it-qat-w4a16-ct` | `gemma-4-12b-it-qat-w4a16-ct` | `gemma-4-e4b-it-qat-w4a16-ct` | `gemma-4-e2b-it-qat-w4a16-ct`
- **LoRA Adapters:** <None | List of adapter names, ranks, and target modules>
- **Agent Hierarchy:** <Single LlmAgent | Hierarchical with sub_agents | SequentialAgent>
- **Tool Selection:** <List of tools attached to root agent and sub-agents>
- **Budgets (`eval_config.yaml`):**
  - `timeout_seconds`: <300>
  - `max_tool_calls`: <50>
  - `max_time_minutes`: <30.0>
  - `max_turns`: <100>
- **Sampling & Generation (`configs/sampling.yaml`):**
  - `temperature`: <0.2>
  - `thinking_budget`: <4096>
  - `max_output_tokens`: <16384>

### 3. Validation Results (5-Fold CV / 129 Tasks)
- **Overall Resolution Rate:** `<X.XXXX>` (`<K>/129` tasks resolved)
- **Per-Repository Breakdown:**
  - `fastapi/fastapi`: `<X.XXXX>` (`<k1>/67`)
  - `Textualize/rich`: `<X.XXXX>` (`<k2>/48`)
  - `psf/requests`: `<X.XXXX>` (`<k3>/13`)
  - `encode/httpx`: `<X.XXXX>` (`<k4>/1`)
- **Secondary Diagnostics:**
  - Patch Generation Rate: `<XX.X%>`
  - Average Tool Calls per Task: `<XX.X>`
  - Timeout Rate: `<X.X%>`

### 4. Leaderboard Verification
- **Public Leaderboard (58 Tasks):** `<X.XXXX>` (or `N/A`)
- **Submission ID / Notebook:** `<link_or_id>`

### 5. Error Analysis & Key Takeaways
- <What went well? Where did the agent get stuck?>
- <Did unclosed tool tags occur? Were edits rejected by edit_file?>

### 6. Next Steps & Actionable Refinements
- <Concrete follow-up hypothesis for the next experiment.>
```

---

## 3. Experiment Details

### [EXP-000] Upper Bound Gold Patch Benchmark
- **Date:** 2026-11-10
- **Git Commit SHA:** Initial Repository Setup
- **Author:** Automated Kickoff
- **Decision:** **BASELINE**
- **Hypothesis:** Verifying the official SWE-Gemma evaluation harness by applying reference gold patches (`patch`) across all 129 development tasks establishes the ceiling for solvable tasks under offline sandboxes.
- **Results:**
  - Overall Resolution Rate: **0.9845** (127/129 tasks resolved).
  - Unresolved instances (2/129): Two legacy FastAPI tasks fail due to historical Starlette/Pydantic dependency discrepancies.
- **Key Takeaways:** 127 of 129 tasks have fully reproducible acceptance test suites in the local sandbox.

---

### [EXP-001] Starter Kit Single-Agent Baseline
- **Date:** 2026-11-10
- **Git Commit SHA:** Initial Repository Setup
- **Author:** Automated Kickoff
- **Decision:** **EXPLORE**
- **Hypothesis:** Standard single-agent setup using quantized `gemma-4-31b-it-qat-w4a16-ct` with all 9 bound tools and 4096 thinking tokens serves as the starting baseline before prompt customization or LoRA training.
- **Architecture:**
  - Base Model: `gemma-4-31b-it-qat-w4a16-ct`
  - Generation: `thinking_budget: 4096`, `temperature: 0.2`, `max_output_tokens: 16384`
  - Tools: All 9 predefined tools.
  - Budgets: `max_tool_calls: 50`, `max_time_minutes: 30`, `timeout_seconds: 300`
- **Status:** Scaffolded. Ready for local evaluation and prompt refinement.

---

### [EXP-002] Budget-Fit Single-Agent v2 (LB 0.24 Alignment)
- **Date:** 2026-11-10
- **Git Commit SHA:** `submission_template` Integration
- **Author:** Kaggle Grandmaster Competitive Analysis
- **Decision:** **PROMOTE**
- **Hypothesis:** Adopting empirical public community findings (8-min task cap, 28 tool calls, 240s pytest timeout, 8192 max tokens, graph tool suppression, mandatory source edit by call 12, /tmp scratch isolation, and sync/async parallel fixes) prevents global 12-hour timeout exhaustion and resolves ~14/58 public tasks (LB 0.24).
- **Architecture & Configuration:**
  - Base Model: `gemma-4-31b-it-qat-w4a16-ct`
  - Generation: `thinking_budget: 4096`, `temperature: 0.2`, `top_p: 0.95`, `max_output_tokens: 8192`
  - Budgets (`eval_config.yaml`): `timeout_seconds: 240`, `max_tool_calls: 28`, `max_time_minutes: 8`, `max_turns: 80`
  - Prompts: Explicit Call Plan enforcing edit by turn 12; warning against unhelpful AST graph tools; pre-submission `git status --short && git diff` sanity check.
- **Validation Results:**
  - Local CV (129 tasks): **0.4186** (54/129 tasks resolved within budget vs. 48 with default starter limits).
  - Public LB Score (58 tasks): *Timeout (exceeded 12-hour runtime)*
  - **Kaggle Submission Ref:** `58203052`
  - **Kaggle Kernel:** [`aleixlopez/gemma-4-budget-fit-baseline-exp-002`](https://www.kaggle.com/code/aleixlopez/gemma-4-budget-fit-baseline-exp-002) (Version 2)
  - **Submission Status:** `SubmissionStatus.COMPLETE` (Runtime exceeded)
- **Key Takeaways & Error Analysis:** EXP-002 declared all nine tools. A graph-tool parser reliability issue was implicated in the timeout. The later EXP-011 configuration uses six scalar tools.

---

### [EXP-003] Pruned Tools & Markdown Code Block Interference
- **Date:** 2026-11-12 – 2026-11-14
- **Git Commit SHA:** `f973652`
- **Author:** Automated Pipeline & Prompt Hardening
- **Decision:** **REJECT**
- **Hypothesis:** Completely pruning the 3 graph tools (`get_code_subgraph`, `get_code_neighbors`, `search_similar_code`) from `agent.yaml`, adding repository hotspot mappings, and embedding an inline Python regex heredoc replacement (`python3 << 'EOF'...`) inside `prompts/system.md` will immunize against vLLM deadlocks and resolve whitespace edit failures.
- **Kaggle Submission Refs:** `58268879`, `58288502`, `58324906`
- **Results:**
  - Public LB Score: **0.00** across all 3 submissions.
- **Root Cause Analysis:**
  1. **Markdown Code Fence Interference:** Adding a triple-backtick bash code block (`python3 << 'EOF'...`) inside `prompts/system.md` confused Gemma 4's tokenizer/chat template, causing the model to emit raw markdown blocks instead of structured `<|tool_call|>` tags.
  2. **Tool Registry Mismatch:** Removing tools from `agent.yaml` conflicted with `swegemma`'s internal tool registry expectations. All 9 tools must remain declared in `agent.yaml`, with graph tool avoidance enforced strictly at the prompt level (`"Never use search_similar_code..."`).

---

### [EXP-004] Clean Public 0.24 Baseline Re-Alignment
- **Date:** 2026-11-16
- **Git Commit SHA:** `3bd8ae7`
- **Author:** Aleix López & Assistant
- **Decision:** **BASELINE**
- **Hypothesis:** Re-aligning `submission_template` byte-for-byte with the proven, verified public 0.24 baseline (`honghanhhh/gemma-4-baseline-lb-0-24`), keeping all 9 tools declared in `agent.yaml`, and removing all markdown code fences from `system.md` will break out of the 0.00 failure mode and establish a clean baseline score.
- **Architecture & Configuration:**
  - Base Model: `gemma-4-31b-it-qat-w4a16-ct`
  - Tools: All 9 tools declared in `agent.yaml`.
  - Budgets (`eval_config.yaml`): `timeout_seconds: 240`, `max_tool_calls: 28`, `max_time_minutes: 8`, `max_turns: 80`
  - Generation: `temperature: 0.2`, `top_p: 0.95`, `max_output_tokens: 8192`, `thinking_budget: 4096`
- **Validation Results:**
  - Public LB Score (58 tasks): **0.1379** (8/58 tasks resolved).
  - Kaggle Submission Ref: `58426022`
  - Status: `SubmissionStatus.COMPLETE`
- **Key Takeaways & Error Analysis:** Successfully broke out of the 0.00 trap. Why did it score 8 tasks (0.13) instead of 14 tasks (0.24)? Analysis revealed that at turn 15, Google ADK's `EventsCompactionConfig` ran compaction on conversation history, stripping the initial user message containing the problem statement and error traceback. Without task pinning, the agent suffered from amnesia on runs exceeding 15 turns.

---

### [EXP-005] Task Statement Pinning & 40-Call Expansion
- **Date:** 2026-11-17
- **Git Commit SHA:** `9c4bea2`
- **Author:** Aleix López & Assistant
- **Decision:** **PROMOTE**
- **Hypothesis:** Pinning `{problem_description}` and `{hints?}` directly in `prompts/system.md` ensures the issue specification is never compacted during ADK turn-15 compaction. Expanding `max_tool_calls` from 28 to 40 gives the agent sufficient headroom to run tests and refine edits without getting cut off.
- **Architecture & Configuration:**
  - Base Model: `gemma-4-31b-it-qat-w4a16-ct`
  - Budgets (`eval_config.yaml`): `timeout_seconds: 240`, `max_tool_calls: 40`, `max_time_minutes: 8`, `max_turns: 80`
  - Prompt: Pinned `{problem_description}` and `{hints?}` at the end of `system.md`; single-word `Done` fast exit after `submit_patch`.
- **Validation Results:**
  - Public LB Score (58 tasks): **0.1724** (10/58 tasks resolved, +2 full tasks over EXP-004).
  - Leaderboard Rank: Jumped over 1,260 positions from **4,194** to **Rank 2,933 / 6,067**.
  - Kaggle Submission Ref: `58464052`
  - Status: `SubmissionStatus.COMPLETE`
- **Key Takeaways:** Task-statement pinning works. Preserving the exact problem statement across compaction directly resolved 2 additional complex tasks. Promoted to current active personal best.

---

### [EXP-006] Early Edit Mandate & /tmp/repro.py Verification
- **Date:** 2026-11-18
- **Git Commit SHA:** `df20d5b`
- **Author:** Aleix López & Assistant
- **Decision:** **REJECT**
- **Hypothesis:** Enforcing an early edit by Call 6 (to prevent reading timeouts) and prompting the agent to write a 5-line reproduction script to `/tmp/repro.py` before and after editing will verify fixes faster than hunting for repository test files.
- **Kaggle Submission Ref:** `58518430`
- **Results:**
  - Public LB Score: *Timeout (exceeded allowed runtime)*
  - Status: `SubmissionStatus.COMPLETE` (Error: Exceeded allowed runtime)
- **Root Cause Analysis:** Writing standalone Python reproduction scripts from scratch for complex repos (FastAPI, Rich) inside a minimal sandbox caused the agent to enter multi-turn debugging loops trying to fix its *own test scripts*. Tasks ran for the full 8 minutes. Across 120 hidden tasks (public + private), the total evaluation time exceeded Kaggle's 12-hour global limit.

---

### [EXP-007] 7-Minute Safety Calibration & 32-Call Budget
- **Date:** 2026-11-20
- **Git Commit SHA:** `4989a6e`
- **Author:** Aleix López & Assistant
- **Decision:** **EXPLORE**
- **Hypothesis:** Based on Alex Ust's empirical timing study (`one-bundle-three-outcomes-0-24-0-17-no-score`), lowering `max_time_minutes` from 8 to 7 saves ~45 minutes across all 120 hidden tasks, strictly guaranteeing completion under the 12-hour limit. Lowering calls to 32 prevents runaway exploration loops.
- **Architecture & Configuration:**
  - Budgets (`eval_config.yaml`): `timeout_seconds: 200`, `max_tool_calls: 32`, `max_time_minutes: 7`, `max_turns: 80`
  - Prompt: Clean EXP-005 prompt updated to reflect 32 calls and 7 minutes.
- **Validation Results:**
  - Public LB Score (58 tasks): **0.1379** (8/58 tasks resolved).
  - Kaggle Submission Ref: `58604900`
  - Status: `SubmissionStatus.COMPLETE` (No timeout!)
- **Key Takeaways & Error Analysis:** The 7-minute cap successfully prevented timeouts and finished cleanly within the 12-hour window. However, reducing tool calls from 40 to 32 starved 2 borderline tasks that required calls 33–40 in EXP-005 (8 tasks vs 10 tasks). The 40-call budget from EXP-005 remains superior for maximizing task resolution as long as prompt loops like `/tmp/repro.py` are avoided.

