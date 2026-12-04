# External Notebooks & Community Baselines

This directory is reserved for tracking and documenting external community baselines, public exploratory notebooks, and reference scripts from Kaggle.

## Notable Public Kernels

1. **`getting-started-gemma-4-developer-agent`** (by Ryan Holbrook, Kaggle Staff)
   - Official Kaggle starter notebook introducing the Gemma 4 Developer Agent challenge.
   - Demonstrates local ADK agent compilation, vLLM inference server setup, and sample submission creation.
   - Reference: [https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent](https://www.kaggle.com/code/ryanholbrook/getting-started-gemma-4-developer-agent)

2. **`gemma-4-budget-aware-coding-agent-v2`** (by Igor Zharov)
   - Focuses on operational budget management (`eval_config.yaml`), token compaction, and tool call efficiency.
   - Demonstrates multi-turn continuation handling without triggering model context exhaustion.

3. **`gemma-4-developer-agent-small-model-leaderboard`** (by Ryan Holbrook)
   - Dedicated tracker for the $10,000 Small Model Development Bonus Prize (Gemma E2B and E4B models).
   - Reference: [https://www.kaggle.com/code/ryanholbrook/gemma-4-developer-agent-small-model-leaderboard](https://www.kaggle.com/code/ryanholbrook/gemma-4-developer-agent-small-model-leaderboard)

4. **`lb-0-22-4-config-files-no-training`** (by Mikkel Chávez Petersen)
   - Demonstrates prompt engineering and tool configuration achieving LB 0.224 without model weight fine-tuning.

## Guidelines for External Notebooks
- Keep large data, raw predictions, and downloaded artifacts out of version control (enforced via `.gitignore`).
- When importing community code or ideas, attribute the author and link to the source kernel in `EXPERIMENTS.md`.
