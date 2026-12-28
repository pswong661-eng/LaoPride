## SounadaConcept Frontier Lao Leaderboard (36-Item Native-Verified Gold Benchmark)

**How to read these results:** this is a small pilot on 36 questions, scored automatically for Thai mixing, and built by the same team as the training data. Small score gaps (such as 91.54 vs. 91.21) are not meaningful, and the score does not measure overall Lao quality: some frontier models used far more of the expected Lao terms.

| Rank | Model | Pure-Lao Score (0–100) | Pure-Lao Pass Rate | Thai-Creep Rate ↓ | Direct Thai Script ↓ | Expected Lao Recall | Avg Lao Ratio |
| ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | **sail/Sailor2-8B-Chat + SounadaConcept (SFT+DPO)** | **91.54** | 100.00% | 0.00% | 0.00% | 66.20% | 99.91% |
| 2 | **Grok 4.7** | **91.21** | 91.67% | 8.33% | 0.00% | 86.57% | 99.81% |
| 3 | **Claude Sonnet 5.6** | **86.55** | 83.33% | 16.67% | 2.78% | 89.81% | 99.31% |
| 4 | **sail/Sailor2-8B-Chat (BASE)** | **82.44** | 88.89% | 11.11% | 2.78% | 60.65% | 95.02% |
| 5 | **GPT-4.1** | **79.55** | 80.56% | 19.44% | 2.78% | 68.98% | 99.39% |
| 6 | **Gemini 3.8 Flash** | **72.90** | 80.56% | 11.11% | 0.00% | 44.91% | 93.05% |
