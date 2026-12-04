# Competition Forum Intelligence & Traps Audit

**Last Updated:** November 10, 2026

This document compiles critical empirical findings, host announcements, and hidden software bugs harvested from high-vote and newly posted Kaggle discussion threads.

---

## 1. Critical Host & Software Traps

### Graph-tool parser reliability
The historical EXP-007 template and EXP-005 control both declared nine tools. EXP-011 and the Patchsmith reproduction use six scalar tools to avoid a parser reliability issue.

---

## 2. Leaderboard Reality & Variance Analysis

### 📊 [Topic 757588] The Public 0.24 Resubmission Reality (Nov 10, 2026)
- **Empirical Measurement:** Resubmitting the top public 0.24 bundle (`honghanhhh/gemma-4-baseline-lb-0-24`) unchanged scored **0.17** for independent competitors.
- **Mathematical Root Cause:** With exactly 58 public tasks ($\Delta = 1/58 \approx 0.0172$), run-to-run standard deviation is **1.5 to 3 tasks** ($\pm 0.034$ to $\pm 0.052$). Resolving 14 tasks vs. 10 tasks is normal statistical variance ($\sigma \approx 2.2$).
- **Leaderboard Distribution (Nov 10, 2026):**
  - Top 1 team: 0.29 (17/58)
  - 11 teams: 0.24 (14/58)
  - 74 teams: 0.22 (13/58)
  - 416 teams: 0.20 (12/58)
  - 964 teams: 0.17 (10/58)
  - Median: 0.15 (9/58)
- **Strategic Rule:** Never trust a single Public LB delta under $\pm 0.034$. All real algorithmic and prompt gains must be validated against our 129 local development tasks using 5-fold CV.

---

## 3. Modeling & Hardware Benchmarks

### 🧠 [Topic 750974] 31B vs. 12B vs. E4B on 4x NVIDIA L4 GPUs
- **31B Dominance:** Solves $31\%\text{--}44\%$ of tasks; 12B solves only $17\%$.
- **Verbosity Counter-Effect:** Although 12B decodes faster ($62\text{ t/s}$ vs. $34\text{ t/s}$), it outputs ~12,400 tokens/task vs. 31B's ~8,100 tokens/task. Consequently, average task runtime is virtually identical (275s vs. 296s).
- **Timeout Risk:** Under an 8-minute cap, 12B failed to complete the 12-hour evaluation and received zero score.
- **E4B Baseline:** E4B completes tasks in 1.8 minutes but achieves **0% resolution** out of the box due to editing incorrect files.

### ⚠️ [Topic 755677] LoRA Zero-Score Failure Modes
- Teams fine-tuning LoRA adapters on `gemma-4-31b-it-qat-w4a16-ct` frequently score **0.00** on Kaggle despite positive local loss curves.
- Failure triggers:
  1. Unpacked archive $> 3\text{ GiB}$ (instant disqualification).
  2. Increased decoding latency on quantized base models pushing tasks beyond the 8-minute limit.
  3. Key naming mismatches in `adapter_config.json` rejected by host vLLM.

---

## 4. The 12-Hour Evaluation Ceiling & Timing Calibration

### ⏱️ [Empirical Timing Study] The 8-Minute Boundary Trap (Alex Ust & Hitarth Jain)
- **The Hidden Total:** Kaggle evaluates **~120 hidden tasks** (58 public + ~62 private) in Stage 1 within a strict **12-hour global session limit**.
- **Why 8-Minute Caps Abort:** In `one-bundle-three-outcomes-0-24-0-17-no-score`, submitting the exact public 0.24 baseline at `max_time_minutes: 8` timed out without a score because average task execution plus container startup pushed total runtime to $\sim 13\text{ hours}$.
- **The 7-Minute Insurance:** Setting `max_time_minutes: 7` and `max_tool_calls: 32` saves $\sim 45\text{ minutes}$ across the 120-task run, guaranteeing completion within the 12-hour window. Data across 101 training tasks proves $>95\%$ of solved tasks complete their final edit before minute $6.5$.
- **Lesson 3 (Moran Zavdi):** Empty-diff timeouts almost always opened the correct file by Call 2, but spent excessive turns exploring. Restricting exploration and enforcing early action prevents budget exhaustion.
