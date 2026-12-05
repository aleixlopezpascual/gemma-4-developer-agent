# Choosing final Kaggle submissions

When a competition ranks the better of two selected submissions, choose the pair with the best chance that **either entry individually reaches your target**. Confirm the scoring rule, number of slots, and selection deadline for each competition. [Gemma 4 Developer Agent rules](https://www.kaggle.com/competitions/gemma-4-developer-agent/rules)

## The Patchsmith decision

| Candidate | Corrected replay | Private score | Selected |
| --- | ---: | ---: | --- |
| EXP-011 | 22/41 | 0.17 | Yes |
| EXP-005 | 21/41 | 0.12 | Yes |
| Patchsmith v7 | 21/41 | 0.18 | No |

Patchsmith's displayed **0.18** was in the silver score band in the December 3 snapshot. Before the deadline, EXP-005 and Patchsmith tied on the corrected replay, and 36 of its 41 tasks came from FastAPI and Rich. We chose EXP-005 using its higher public score and a one-task advantage in the pair's combined coverage. Combined coverage measures how many tasks an ideal selector could solve by choosing a patch for each task. Kaggle evaluated each submitted bundle separately. The evidence available at selection time left the second slot uncertain. [Corrected replay](https://www.kaggle.com/code/aleixlopez/gemma-patchsmith-cpu-replay/versions/1) · [Kaggle submissions](https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions) · [Private leaderboard](https://www.kaggle.com/competitions/gemma-4-developer-agent/leaderboard?tab=private)

## Process for the next competition

1. **Reserve a final holdout on Day 1.** Match the expected private split, including meaningful groups such as repositories or time periods. Keep those labels and results out of tuning until the shortlist is frozen. Keep three credible candidates eligible when the submission budget allows it.
2. **Run matched evaluations before the final 48 hours.** Evaluate the exact candidate versions on the same held-out tasks with the official metric and runtime rules. Repeat stochastic runs and retain task-level outcomes, elapsed time, and failures. Check whether the ordering changes across seeds or groups.
3. **Score pairs using the leaderboard rule.** For each private-like split or repeat, compute each candidate's full score independently, then take the better score for each pair. Compare how often each pair clears plausible medal cutoffs. When results depend on the cutoff or task mix, record that sensitivity. For a close second slot, favor a competitive challenger with measured strengths under conditions where the first entry struggles. On a small public board, use a single public score as a diagnostic.
4. **Select and verify both entries at least a day early.** Record the exact submission IDs, their validation evidence, the reason for each slot, and what new evidence would justify a swap. Confirm both versions have completed successfully and recheck the selection in Kaggle after any change.

**Decision record:** `Deadline and scoring rule | selected submission IDs | matched validation results and failures | why this pair | evidence that would change it | selection verified at`
