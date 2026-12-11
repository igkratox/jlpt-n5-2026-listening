# JLPT N5 聴解 (Listening) Mock Exam — 2026年12月

A standalone, zero-dependency JLPT N5 Listening CBT web app built from the **2026.12 JLPT N5 Listening script & answer key** (`問題1`–`問題4`, 24 questions total), featuring:
- **Japanese Multi-Speaker Audio** (`edge-tts` `ja-JP-NanamiNeural` & `ja-JP-KeitaNeural` + `ffmpeg` JLPT-paced pauses & chimes)
- **JLPT-Style Illustrations** for `問題1` (Q1–Q7) and `問題3` (Q1–Q5)
- **Two Modes**:
  - **Real JLPT Mode**: 30-minute timer + 1-play lock per question
  - **Practice Mode**: Unlimited audio replay + optional Japanese script peek
- **IRT Scaled Scoring (0–60, Pass ≥ 19)** calibrated from an **N5 student's perspective** on a **15,200-examinee cohort**

## Quick Start

Serve locally or deploy directly to GitHub Pages:

```bash
python3 -m http.server 8080
```

Then open `http://localhost:8080`.

## N5 Student Difficulty & Estimated Score Guide (N = 15,200)

| Raw Score (24 Qs) | Est. IRT Scaled Score (60) | Sectional Result (≥ 19) | Est. Cohort Percentile |
|---:|---:|:---:|---:|
| 5 / 24 | ~10 / 60 | Fail | Bottom ~10% |
| 8–9 / 24 | **19–21 / 60** | **Pass Threshold** | ~20–25% |
| 12 / 24 | ~28 / 60 | Pass | ~38% |
| 16 / 24 | ~37 / 60 | Pass (Cohort Avg) | ~55% |
| 20 / 24 | ~48 / 60 | Pass | ~82% |
| 24 / 24 | **60 / 60** | Pass | Top 0.1% |

*(Note: Because 2PL IRT weights harder items like `問題1-4`, `問題2-4`, `問題2-6` more strongly than basic items like `問題3-1`, two students with the same raw score can differ by ±2 scaled points depending on which questions they got right.)*
