# FaceCheck Paper Reviews — 5-Minute Speech Draft

**Total target:** ~5:00 (≈ 720 words at conversational pace, 140-150 wpm)
**Slide cues are in [brackets].** Numbers in parentheses are word/time budgets per slide.

---

## [Slide 1 — Title]  (~15 sec, ~35 words)

Hi everyone — I'm Eason. My capstone project is **FaceCheck**, a daily selfie-based health monitor. Today I'll walk through the two papers I reviewed that ground this project in prior work.

---

## [Slide 2 — Why these two papers]  (~50 sec, ~125 words)

Quick reminder of the project: the user takes one selfie a day, the Claude Vision model extracts facial signals like eye redness or pallor, and an agentic layer watches for trends and raises alerts when things look off.

The research question is whether a vision LLM can extract meaningful health signals from ordinary photos, with no medical hardware.

I picked two papers to ground that question. **One seminal**: Esteva 2017, the canonical "AI-on-photos matches doctors" paper, which proves the feasibility ceiling. **One recent**: Bontempi 2025 — *FaceAge* — published a few months ago in Lancet Digital Health, which is the closest published cousin of FaceCheck. Together they give me feasibility plus the strongest available empirical support.

---

## [Slide 3 — Paper 1: Esteva 2017]  (~90 sec, ~225 words)

Paper one: Esteva and colleagues at Stanford, in *Nature*. They fine-tuned an Inception v3 network on 129,000 clinical photos covering 2,000 skin diseases, then benchmarked it against 21 board-certified dermatologists on biopsy-proven test sets. The CNN matched or beat every dermatologist — AUC 0.96 and 0.94 on the two binary tasks. This is the foundational result that consumer-grade photos plus deep learning can hit clinical-quality accuracy.

I have four critiques and extensions.

**First**, their test set is curated and biopsy-proven — real smartphone photos are messier, and follow-up work has shown sharp accuracy drops under uncontrolled conditions. FaceCheck has to evaluate on uncontrolled photos from day one, because that's the deployment condition.

**Second**, the dataset is closed and the model is a specialist CNN — limits reproducibility. FaceCheck side-steps this by using a publicly accessible foundation model, but inherits the opacity of *its* training data instead.

**Third**, I adopt their evaluation framework — held-out labeled set, expert benchmark, consistency analysis — but I adapt it for the prompted-LLM era. So this paper is both my methodological template and my contrast.

---

## [Slide 4 — Paper 2: FaceAge 2025]  (~90 sec, ~225 words)

Paper two: Bontempi and colleagues at Harvard, in *Lancet Digital Health*, published this past spring. They trained a deep regressor on 56,000 healthy faces to estimate biological age from a single photo, then validated on 6,000 cancer patients across two hospitals.

Two big findings. Cancer patients look on average 4.79 years older than their chronological age. And FaceAge is an *independent* predictor of overall survival — it adds prognostic value beyond what physicians alone provide. This is the strongest published evidence yet that face photos encode systemic health, not just dermatology.

Again, four points.

**One**, this paper directly reinforces FaceCheck's premise — but FaceAge is a single black-box scalar, while FaceCheck decomposes the signal into named, user-actionable biomarkers. The trade is real: scalar may be more accurate, but my structured signals are more useful for a non-clinical user.

**Two**, FaceAge is cross-sectional — one photo per patient, one time point. FaceCheck's contribution is exactly the longitudinal piece that's missing here: daily delta-signals, rolling averages, rising-streak detection.

**Three**, population mismatch. FaceAge validates on cancer patients in active treatment; My project targets healthy daily users. So FaceAge motivates my project but doesn't validate it directly — I'll be careful about that in my final report.

---

## [Slide 5 — How these papers shape FaceCheck]  (~50 sec, ~125 words)

To wrap up: Esteva 2017 gives me **feasibility** — consumer photos to clinical-grade AI assessment is real and benchmarkable. FaceAge 2025 gives me **empirical support** — face photos carry systemic health signals beyond skin disease.

Neither paper does multi-signal extraction, longitudinal trend detection, or proactive agentic alerts. That's the open frontier — and that's exactly where FaceCheck's contribution sits: interpretable signals, daily monitoring, threshold-plus-streak alerts.

For evaluation, I inherit Esteva's rigor — labeled test set, consistency study — and I'll use FaceAge's open-source model as a baseline signal alongside my own.

Thank you — happy to take questions.

---

## Delivery notes

- **Pace yourself on Slide 3 and 4** — those are the dense slides. If you're running long, drop the fourth critique on each (the "evaluation framework adapted" point on Esteva, and the "population mismatch" point on FaceAge); the first three are the most important.
- **Practice the transition between slides 3 and 4**: "Paper one is feasibility; paper two is the closest published cousin." That's your verbal hinge — it tells the audience why both papers belong together.
- **Slide 5 is your "delta" slide** — speak more slowly here. This is the moment where the audience should understand exactly what FaceCheck adds. Don't rush it.
- If asked "why not three papers?" the honest answer is: you also have LLaVA in your bibliography for the methodological side, but for a 5-minute talk two papers gives you room to actually critique rather than skim.
