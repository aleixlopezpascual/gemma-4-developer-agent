# Competition Overview: Google - The Gemma 4 Developer Agent Competition

## 1. Executive Summary & Objective

- **Competition Title:** Google - The Gemma 4 Developer Agent Competition
- **Host / Sponsor:** Google DeepMind / Google LLC (Mountain View, CA, USA)
- **Competition URL:** [https://www.kaggle.com/competitions/gemma-4-developer-agent](https://www.kaggle.com/competitions/gemma-4-developer-agent)
- **Paper Track URL:** [https://www.kaggle.com/competitions/gemma-4-developer-agent-paper](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper)
- **Tagline:** *"Accelerate research in autonomous coding agents"*

Today's top-performing software engineering agents (SWE agents) rely heavily on frontier, cloud-hosted proprietary API models running on massive server clusters. While these agents demonstrate remarkable problem-solving on benchmarks like SWE-bench, their cloud dependency prevents offline operation, introduces data privacy concerns for proprietary codebases, and makes autonomous development inaccessible to developers lacking commercial infrastructure.

The goal of this competition is to post-train and architect autonomous developer agents powered by open **Gemma 4** models that run fully offline on standard developer hardware (benchmarked on 4x NVIDIA L4 GPUs). Competitors build agents that can autonomously:
1. Ingest real-world natural-language bug descriptions and feature requests.
2. Explore complex Python repositories using a suite of file, execution, and code-graph navigation tools.
3. Diagnose the root cause of failures and plan surgical edits.
4. Implement code fixes, execute local tests or inline assertions inside an isolated sandbox, and draft clean unified git diff patches.

---

## 2. Prize Structure & Tracks

Total prize pool across all tracks is **$110,000 USD**:

### Main Prediction Track: $65,000 USD
Awarded based on the final Private Leaderboard Resolution Rate ranking:
- **1st Place:** $37,000 USD
- **2nd Place:** $18,000 USD
- **3rd Place:** $10,000 USD

### Research Paper Track: $35,000 USD
Dedicated to original, unpublished research papers exploring:
- Parameter-efficient fine-tuning (PEFT / LoRA) and Reinforcement Learning (RL) tailored for autonomous coding agents.
- Novel techniques for code graph generation, AST parsing, and semantic graph embedding.
- Benchmarks and datasets targeting structured code generation and repository-scale reasoning.
- LLM reasoning over large-scale software dependency graphs.

### Bonus Prize: Small Model Development: $10,000 USD
Dedicated to small-footprint developer agents:
- Awarded to the highest-ranking submission on the final leaderboard utilizing **Gemma E2B** or **Gemma E4B** as its base model.
- Same submission rules and tie-breaking criteria apply.
- Submissions remain fully cross-eligible for general leaderboard prizes and the Paper Track.

---

## 3. Competition Timeline & Key Dates

| Milestone | Date (UTC) | Details |
| :--- | :--- | :--- |
| **Start Date** | September 23, 2026 | Competition launch and data release |
| **Paper Track Deadline** | November 12, 2026 (11:59 PM UTC) | Deadline to submit research papers |
| **Entry Deadline** | November 25, 2026 (11:59 PM UTC) | Must accept competition rules before this date |
| **Team Merger Deadline** | November 25, 2026 (11:59 PM UTC) | Last day to form or merge teams (max 5 members) |
| **Final Submission Deadline** | December 2, 2026 (11:59 PM UTC) | Final day to upload submissions and select 2 final entries |

---

## 4. Hardware Environment & Runtime Limits

Submissions run inside a dedicated, air-gapped Kaggle container environment equipped with upgraded accelerators:

- **Compute Infrastructure:** 4 × NVIDIA L4 GPUs (24 GB GDDR6 per GPU = **96 GB Total VRAM**).
- **vLLM Inference Server:**
  - `tensor_parallel_size = 4` (sharding model weights and KV cache across all 4 L4 GPUs).
  - `gpu_memory_utilization = 0.90` (~21.6 GB usable per GPU / ~86.4 GB total).
  - `max_model_len = 32768` (combined prompt + reasoning thoughts + output token limit).
  - Dynamic LoRA multi-adapter right-sizing (`max_lora_rank <= 128`).
- **Total Run Budget:** Up to **12 hours** of total wall-clock time across all evaluation tasks on the hidden test set.
- **Per-Task Time Limit:** Default 60 minutes per task (configurable down to lower budgets via `eval_config.yaml`).
- **Network Isolation:** Fully offline (`network_mode="none"`). No internet, PyPI, or external API access during evaluation.
- **Sandbox Isolation:** Each task executes in isolated Docker containers with **4 GB RAM** and **2 vCPUs** limit.

---

## 5. Official Model Registry & Single-Model Rule

Competitors must select exactly one declared base model from the following official quantized variants:

| Model Identifier | Precision | Approx. Weight Footprint (4x L4) | Competition Status |
| :--- | :--- | :--- | :--- |
| `gemma-4-31b-it-qat-w4a16-ct` | W4A16 (INT4 Quantized) | ~16–18 GB (~4.5 GB / GPU) | **Permitted** (Starter Kit Default) |
| `gemma-4-12b-it-qat-w4a16-ct` | W4A16 (INT4 Quantized) | ~6–8 GB (~1.8 GB / GPU) | **Permitted** |
| `gemma-4-e4b-it-qat-w4a16-ct` | W4A16 (INT4 Quantized) | ~3–4 GB (~1.0 GB / GPU) | **Permitted** (Eligible for $10k Bonus) |
| `gemma-4-e2b-it-qat-w4a16-ct` | W4A16 (INT4 Quantized) | ~2–3 GB (~0.7 GB / GPU) | **Permitted** (Eligible for $10k Bonus) |

> **Single Base Model Rule:** All agents, sub-agents, and tools in a submission must share the same base model. However, different sub-agents in the hierarchy may attach specialized LoRA adapters (e.g. `main_lora` for coding, `tool_lora` for AST analysis). Total unpacked submission size including adapters must not exceed **3 GiB**.

---

## 6. Community Wisdom & Critical Gotchas

Insights synthesized from public kernels and top forum discussions:

1. **Leaderboard Split:**
   - The Public Leaderboard evaluates **exactly 58 tasks**.
   - The Private Leaderboard evaluates the remaining hidden test tasks and determines final standings.
2. **Gold Patch Reproducibility:**
   - On the 129 public development tasks, applying the gold `patch` resolves 127/129 tasks under the official hermetic sandbox.
   - 2 legacy FastAPI tasks require exact dependency pins or have brittle test fixtures.
3. **Budget & Token Optimization:**
   - Hitting `max_output_tokens` (16,384) while emitting reasoning thoughts truncates `<|tool_call>` tags before closing. Setting `thinking_budget: 4096` with concise system prompts prevents malformed tool calls.
   - Delegating read-only repository navigation to an `AgentTool` (`skip_summarization: true`) keeps intermediate `read_file` outputs out of the root coder agent's context history.
4. **Hermetic Test File Rules:**
   - Modifying test files (`tests/`, `test_*.py`) or test runner configurations (`conftest.py`, `pytest.ini`, `pyproject.toml`) is automatically stripped before grading. The agent must fix only the underlying library source code.
