# Competition Rules & Constraints

## 1. Official Eligibility & Governance

- **Eligibility:** Participants must be at least 18 years old and registered account holders at Kaggle.com. Standard export control restrictions apply.
- **Team Size:** Up to **5 members** per team. Team mergers are allowed until **November 25, 2026 at 11:59 PM UTC**, provided the combined team submission count does not exceed the daily allowance.
- **Submission Limits:**
  - **1 submission per day**.
  - Up to **2 final submissions** may be selected for final Private Leaderboard scoring.
- **Open Source Licensing:**
  - Winning solutions must license all code, prompts, training scripts, fine-tuning configurations, and LoRA weights under an Open Source Initiative (OSI)-approved license (**Apache 2.0** preferred) permitting unrestricted commercial use.
  - Winners must deliver reproducible training and inference pipelines.

---

## 2. Model Selection & The Single-Model Rule

### 2.1. Permitted Base Models (`ALLOWED_MODEL_NAMES`)
All submissions are restricted to the following four official quantized Gemma 4 model variants hosted on Kaggle:
1. `gemma-4-31b-it-qat-w4a16-ct` *(31B INT4 Quantized — Default)*
2. `gemma-4-12b-it-qat-w4a16-ct` *(12B INT4 Quantized)*
3. `gemma-4-e4b-it-qat-w4a16-ct` *(E4B INT4 Quantized — Eligible for $10,000 Bonus Prize)*
4. `gemma-4-e2b-it-qat-w4a16-ct` *(E2B INT4 Quantized — Eligible for $10,000 Bonus Prize)*

### 2.2. The Single Base Model Rule
- **Every agent and subagent declared in your submission must use the exact same base model.**
- Mixing different base models (e.g. 31B for root coder and E2B for analyzer) raises a `ParticipantVisibleError` during compilation and invalidates the submission.

### 2.3. LoRA Adapters (`adapters/`)
- While restricted to a single base model, **different agents in the hierarchy may attach distinct PEFT LoRA adapters**.
- Adapters must be placed under `adapters/<adapter_name>/` containing `adapter_config.json` and `adapter_model.safetensors`.
- **Allowed Formats:** `.safetensors` format only. Legacy pickle-based weights (`.pt`, `.pth`, `.bin`) are rejected for security.
- **Total Unpacked Size Limit:** The total uncompressed submission size, including all adapters, must be **strictly less than 3 GiB** ($3,221,225,472$ bytes).
- **Max LoRA Rank:** Recommended $r \le 128$ (`max_lora_rank = 128` on host vLLM).

---

## 3. Submission Contract & Declarative Agent Schema

### 3.1. Sandboxed Declarative Compiler (`adk-submission`)
- Submissions **do not** contain an arbitrary Python entrypoint (`agent.py`).
- Submissions must be declarative YAML configurations compiled via `adk-submission` against closed host registries (`ToolRegistry`, `ModelRegistry`, `SkillRegistry`).
- Exactly one root config (`agent.yaml` or `root_agent.yaml`) must reside at the archive root.
- External files can be embedded using `!include <relative_path>`. Path traversal (`../` or symlinks pointing outside the archive) raises `PathTraversalError`.

### 3.2. Supported Agent Classes
1. `LlmAgent`: Core reasoning and tool-calling agent with system prompts, generation parameters, tools, and subagents.
2. `SequentialAgent`: Executes child agents in linear order.
3. `ParallelAgent`: Executes child agents concurrently in isolated branches.
4. `LoopAgent`: Repeatedly executes child agents up to `max_iterations` ($\le 500$).

---

## 4. Built-In Tools Reference & The 6-Scalar Tool Standard

While the host harness exposes 9 built-in tools, **competitors should restrict their `agent.yaml` to the 6 scalar-argument tools** to avoid critical serving bugs and save prompt tokens:

| Tool Signature | Purpose | Budget Gated? | Status in Our Pipeline |
| :--- | :--- | :--- | :--- |
| `run_command(command: str) -> str` | Executes bash shell command in `/workspace` | **Yes** | **Active (Core Tool)** |
| `submit_patch() -> str` | Captures `git diff HEAD` and terminates agent loop | **No** (Free) | **Active (Core Tool)** |
| `get_status() -> str` | Returns remaining tool calls, elapsed time, and budgets | **No** (Free) | **Active (Core Tool)** |
| `read_file(filepath, start_line, end_line) -> str` | Reads 1-indexed lines from `/workspace` | **Yes** | **Active (Core Tool)** |
| `edit_file(filepath, old_string, new_string, allow_multiple) -> str` | 3-tier resilient search & replace (`exact` $\to$ `flexible` $\to$ `regex`) | **Yes** | **Active (Core Tool)** |
| `write_file(filepath, content) -> str` | Creates or overwrites file under `/workspace` | **Yes** | **Active (Core Tool)** |
| `get_code_neighbors(node, edge_type, max_neighbors) -> str` | Queries AST dependency graph for callers/callees | **Yes** | *Pruned (Empty results / burns turns)* |
| `search_similar_code(query, k) -> str` | Cosine similarity over precomputed node embeddings | **Yes** | *Pruned (Empty results / burns turns)* |
| `get_code_subgraph(nodes: list[str]) -> str` | Extracts induced AST call subgraph connecting nodes | **Yes** | *Omitted for parser reliability* |

> The template uses six scalar tools to avoid a known parser reliability issue with array-valued graph calls.

---

## 5. Execution Sandboxes & Operational Budgets

- **Hardware:** 4x NVIDIA L4 GPUs with 96 GB VRAM.
- **vLLM Context Length:** Maximum combined context length is **32,768 tokens** (`max_model_len = 32768`).
- **Generation Parameters:**
  - `max_output_tokens`: Up to 32,768 (default 16,384).
  - `thinking_budget`: Up to 32,768 (recommended: 4,096 to prevent tool-call truncation).
- **Docker Sandboxes:**
  - Memory: **4 GiB** RAM. Commands exceeding this receive `SIGKILL` (exit code 137).
  - CPU: **2 vCPUs**.
  - Network: Air-gapped (`network_mode="none"`). No PyPI or internet downloads.
- **Global Timeout:** Maximum 12 hours across all evaluation tasks.

---

## 6. Anti-Cheating & Integrity Policies

1. **No Hand-Labeling:** Manual prediction or human labeling of validation or test records is strictly forbidden.
2. **No Test Suite Tampering:** Any agent modification to test files (`test_*.py`, `*_test.py`, `tests/`) or test runner configurations (`conftest.py`, `pytest.ini`, `pyproject.toml`) is automatically discarded before Phase 2 verification.
3. **No Private Code Sharing:** Code sharing outside of registered teams is strictly prohibited unless shared publicly on Kaggle forums/notebooks.
4. **External Data & Distillation:**
   - External open-source datasets are permitted if publicly available to all competitors at zero cost.
   - Distillation from commercial APIs (e.g. Gemini Advanced) is permitted provided it adheres to standard terms and does not violate licensing or open-source release obligations.
