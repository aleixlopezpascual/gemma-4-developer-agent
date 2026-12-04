# Data Architecture & Specifications

## 1. Overview & Dataset Strategy

The competition dataset is modeled after real-world open-source software engineering benchmarks (similar to SWE-bench) and provides:
1. **129 Development Benchmark Tasks** (`tasks.jsonl`) spanning popular open-source Python repositories.
2. **Git Repository Snapshots** (`snapshots/*.tgz`) at exact base commits prior to bug resolution.
3. **Serialized Abstract Syntax Tree (AST) Dependency Graphs** (`graphs/*.json`) backing code-intelligence tools.
4. **Pre-Computed Dense Code Embeddings** (`embeddings/*.npz`) backing offline semantic search.
5. **Pre-Compiled Offline Wheelhouse** (`wheels/*.whl`) providing hermetic, offline dependency installations.
6. **Container Configurations** (`docker/` and `sandbox/setup.py`) defining the execution sandbox.

---

## 2. Primary Tasks Benchmark (`tasks.jsonl`)

`tasks.jsonl` is a line-delimited JSON file located at `data/raw/tasks.jsonl` (1.9 MB). It contains **129 benchmark instances** across 4 major open-source Python libraries:

| Repository | Category | Task Count | Share (%) |
| :--- | :--- | :--- | :--- |
| `fastapi/fastapi` | Modern Async Web Framework | 67 | 51.9% |
| `Textualize/rich` | Terminal Formatting & CLI UI | 48 | 37.2% |
| `psf/requests` | Standard HTTP Client | 13 | 10.1% |
| `encode/httpx` | Next-Gen Async/Sync HTTP Client | 1 | 0.8% |
| **Total** | | **129** | **100.0%** |

### 2.1. Task Record Schema

```json
{
  "instance_id": "fastapi_11194",
  "repo": "fastapi/fastapi",
  "base_commit": "ee22a4b8ca46dcce26c8c183afc4992a888d8be2",
  "problem_statement": "👷 Automate release preparation\n\n## Pull Request\n\n...",
  "hints_text": "Review comment: make sure typer CLI runner is invoked with...",
  "patch": "diff --git a/fastapi/routing.py b/fastapi/routing.py\n--- a/fastapi/routing.py\n+++ b/fastapi/routing.py\n@@ -142,6 +142,8 @@ ...",
  "test_patch": "diff --git a/tests/test_prepare_release.py b/tests/test_prepare_release.py\nnew file mode 100644\n--- /dev/null\n+++ b/tests/test_prepare_release.py\n@@ -0,0 +1,307 @@\n+...",
  "created_at": "2024-03-15T18:24:10Z"
}
```

### 2.2. Field Definitions

| Field Name | Type | Description |
| :--- | :--- | :--- |
| `instance_id` | `str` | Unique benchmark identifier combining repository name and issue/PR number (e.g. `fastapi_11194`, `rich_3454`). |
| `repo` | `str` | GitHub repository identifier in `owner/repo` format (`fastapi/fastapi`, `Textualize/rich`, `psf/requests`, `encode/httpx`). |
| `base_commit` | `str` | 40-character hexadecimal Git commit SHA representing the repository state immediately before the fix. |
| `problem_statement` | `str` | Natural-language bug report, issue description, or PR description provided to the agent as the task prompt. |
| `hints_text` | `str` | Optional maintainer issue comments or reviewer hints providing supplementary context (may be empty). |
| `patch` | `str` | Reference unified `git diff` solution patch resolving the issue (provided for local training/evaluation; hidden on test set). |
| `test_patch` | `str` | Unified `git diff` patch containing unit tests executed by `pytest` in Phase 2 grading (provided for local verification; hidden on test set). |
| `created_at` | `str` | ISO-8601 creation timestamp for temporal validation filtering. |

---

## 3. Supplementary Data Directories

### 3.1. Repository Snapshots (`snapshots/`)
- Contains 129 compressed tarballs (`snapshots/<instance_id>.tgz`).
- Each tarball contains a full Git working tree reconstructed up to `base_commit` via `git fast-export` / `git fast-import`.
- **Zero Future History:** All commits after `base_commit` are pruned so agents cannot inspect future commits or leak reference patches.

### 3.2. AST Code Graphs (`graphs/`)
- Contains 256 serialized NetworkX Abstract Syntax Tree (AST) call and dependency multigraphs in JSON format (129 task-named `<instance_id>.json` + 127 commit-named `<repo>_<commit>.json`).
- Backs the `get_code_neighbors` and `get_code_subgraph` agent tools.
- **Graph Schema:**
  - `directed`: `true`, `multigraph`: `true`.
  - `nodes`: List of symbol objects:
    - `id`: Fully qualified Python symbol path (e.g., `fastapi.routing._prepare_response_content`).
    - `name`: Dotted identifier matching `id`.
    - `text`: Full Python source code of the function, method, or class at `base_commit`.
  - `edges`: List of directed relationship objects:
    - `source`: Caller / referencing symbol `id`.
    - `target`: Callee / imported symbol `id`.
    - `type`: Edge category (e.g. `calls`, `imports`).
    - `key`: Integer index distinguishing parallel edges in multigraph.

### 3.3. Node Embeddings (`embeddings/`)
- Contains 256 compressed NumPy archives (`<instance_id>.npz`).
- Backs the offline `search_similar_code` semantic search tool.
- Contains 256-dimensional `float32` dense embedding vectors per AST symbol node.

### 3.4. Offline Wheelhouse (`wheels/`)
- Contains 124 pre-compiled offline binary wheels (`*.whl`) covering dependencies for FastAPI, Starlette, Pydantic, Requests, Rich, HTTPX, Pytest, Typer, Click, and SQLAlchemy.
- Mounted read-only at `/wheels` inside the Docker sandbox for hermetic `pip install --no-index --find-links=/wheels`.

### 3.5. Container Environment (`docker/` & `sandbox/`)
- `Dockerfile.sandbox`: Base container specification (Python 3.13, Git, Pytest, packaging backends).
- `Dockerfile.public`: Public development container variant.
- `imp.py` & `telnetlib.py`: Standard library shims restoring legacy modules removed in Python 3.13.
- `sandbox/setup.py`: Container initialization script that configures editable package installs and creates the clean `baseline` commit.

---

## 4. Hidden Test Split & Leaderboard

- **Public Leaderboard:** Evaluates **58 tasks** curated using the identical pipeline on unseen repository issues.
- **Private Leaderboard:** Evaluates the remaining hidden test tasks to determine final standings and prizes.
- **Data Leakage Safeguards:** Submissions operate air-gapped without network access. Hand-labeling or hardcoding patches by instance ID will fail on the hidden test set.
