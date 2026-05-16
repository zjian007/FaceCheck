# FaceAge — Estimating Biological Age from Face Photographs to Improve Prognostication

**Student Name:** Zhenxing (Eason) Jian
**Email:** zjian@depaul.edu

| | |
|---|---|
| **Article Title:** | FaceAge, a deep learning system to estimate biological age from face photographs to improve prognostication: a model development and validation study |
| **Author(s):** | D. Bontempi, O. Zalay, D. S. Bitterman, N. Birkbak, D. Shyr, F. Haugg, J. M. Qian, H. Roberts, S. Perni, V. Prudente, S. Pai, A. Dekker, B. Haibe-Kains, C. Guthier, T. Balboni, L. Warren, M. Krishan, B. H. Kann, C. Swanton, D. De Ruysscher, R. H. Mak, H. J. W. L. Aerts |
| **Publication Date:** | June 2025 (online May 8, 2025) |
| **Journal / Source:** | *The Lancet Digital Health*, vol. 7, no. 6, art. 100870 (DOI: 10.1016/j.landig.2025.03.002); open code at github.com/AIM-Harvard/FaceAge |

---

## Abstract

Bontempi et al. introduce FaceAge, a two-stage deep learning system (cascaded-CNN face detector plus an Inception-ResNet v1 backbone pre-trained on face recognition) that estimates biological age from a single face photograph. Trained on 56,304 healthy faces from IMDb-Wiki and 2,547 from UTKFace, then clinically validated on 6,196 cancer patients across two institutions, the model achieves a 4.09-year MAE on the 60+ clinical population and demonstrates that the gap between FaceAge and chronological age is an *independent* predictor of cancer survival. The paper is the strongest published empirical support to date for the central premise of my capstone — FaceCheck — that face photographs encode systemic health information beyond dermatology.

## I. SUMMARY

### A. Overview of the Article

The paper asks whether a deep network can estimate "biological age" from a single face photograph and whether that estimate carries clinically actionable information beyond what chronological age already captures. The motivation is cancer prognostication: an objective, low-cost predictor of how a patient is *actually* aging — as opposed to how many calendar years they have lived — would be useful for treatment planning in oncology and palliative care. The result matters because it is the first peer-reviewed publication in a top-tier clinical journal to operationalize "face photograph → systemic health" outside of dermatology, and because the authors release their model and code for independent use. For my capstone project FaceCheck, which proposes daily selfie-based health monitoring, this is the closest published precedent and the strongest available evidence that the input modality is informative.

### B. Key Findings & Methodology

FaceAge is a two-stage pipeline. Stage one is a cascaded CNN face detector (in the MTCNN family) that locates and aligns the face region. Stage two is the age regressor: an Inception-ResNet v1 backbone, originally pre-trained on face *recognition* (Labeled Faces in the Wild, ~98% identity-verification accuracy), produces a 128-dimensional face embedding which a linear regression head maps to a continuous age estimate. The regressor is fine-tuned to predict chronological age on 56,304 IMDb-Wiki photographs of presumed-healthy individuals aged 60+ and validated on 2,547 UTKFace images. The clinical-utility study uses 6,196 cancer patients (4,906 pan-cancer, 573 thoracic, 717 palliative) from Maastro Clinic (NL) and Brigham and Women's Hospital (USA). Three findings stand out: (i) the model achieves a mean absolute error of 4.09 years on the 60+ population (5.87 years on the full age range); (ii) cancer patients' FaceAge exceeds chronological age by 4.79 years on average (p < 0.0001); (iii) FaceAge is an independent predictor of overall survival across cohorts (per-decade hazard ratios 1.117–1.151, all significant), and combining FaceAge with physician prognosis significantly improves discrimination over physicians alone.

## II. CONTENT

### A. Critical Point 1 — Reinforce: Strongest available evidence for FaceCheck's premise, but design trade-off

FaceAge directly reinforces FaceCheck's research question. The paper's clinical results — particularly the independent prognostic value after adjustment for chronological age, sex, and disease stage — establish that face photographs encode systemic health signals well beyond what is visible to a casual observer. This is the strongest peer-reviewed support for the central claim my capstone rests on, and I am genuinely persuaded by it.

However, the same paper that reinforces my premise also exposes a real design trade-off in my own system. FaceAge collapses everything into a single learned scalar (delta-age) — a black-box but accurate signal — whereas FaceCheck decomposes the same modality into named, interpretable biomarkers (eye redness, pallor, cheek texture, skin tone, eye bags). A single learned scalar may capture variance no human-described signal set can recover, but it offers nothing actionable to the user beyond the bare statement "you look older today." FaceCheck's design choice is therefore principally one of *utility for a non-clinical user*, not absolute accuracy. The honest framing in my final report is that FaceCheck and FaceAge are two points on a Pareto frontier between accuracy and interpretability, not that one strictly dominates the other.

### B. Critical Point 2 — Critique: Demographic skew in training and validation

The training corpora — IMDb-Wiki (celebrity photographs harvested from a film database) and UTKFace — are dominated by Western, professionally photographed faces, and the clinical cohorts at Maastro and Brigham are also majority-white. The authors flag this limitation explicitly, which is to their credit, but it constrains the generalizability of every reported metric. FaceCheck inherits a related but distinct demographic concern: it relies on a general vision-language model whose training distribution is broader but more opaque, so I cannot do the kind of per-cohort stratification the FaceAge authors performed. The lesson for my evaluation plan is sharp and concrete: a 20-photo labeled test set is acceptable for a capstone-scale evaluation, but the demographic composition of those 20 photos must be deliberately diverse rather than convenience-sampled, and any reported metric should be reported with a caveat about the small sample.

### C. Critical Point 3 — Extend: Cross-sectional → longitudinal, the temporal gap that defines FaceCheck

Every FaceAge claim in the paper is based on a single photograph per patient at a single time point. The authors do not measure intra-individual change in FaceAge over days or weeks, nor do they relate longitudinal FaceAge trajectories to clinical events. FaceCheck specifically targets this gap: one selfie per day, a 7-day rolling average, and a 3-day rising-streak detector that surfaces direction of change rather than absolute level. The natural research question implied by FaceAge but never tested — *does daily ΔFaceAge carry predictive value beyond a single snapshot?* — is precisely the question my capstone is designed to put pressure on. The cleanest concrete extension is to run FaceAge against my historical selfies on a per-day basis and check whether the day-to-day delta tracks plausible ground-truth events (poor sleep, illness onset). This is the experiment I plan to add to the FaceCheck evaluation chapter.

### D. Critical Point 4 — Critique: Population mismatch warrants careful caveat

FaceAge's strongest results are end-of-life prognostication for cancer patients in active treatment. FaceCheck's intended user is a generally healthy adult performing daily monitoring. The signals that distinguish "cancer patient at elevated risk this month" from "stable on treatment" may not transfer to "user fine today" versus "user about to develop an acute condition." This is not a flaw of FaceAge — the paper is carefully scoped — but it is a critical caveat for any project, including mine, that cites FaceAge as feasibility evidence. My report's "limitations" section will explicitly state that FaceAge's clinical validation does not transfer wholesale to FaceCheck's healthy-user setting, and that FaceCheck's evaluation plan (a 20-photo labeled set, five-or-more-tester usability study) is sized for its own population rather than borrowing FaceAge's clinical confidence.

## III. CONCLUSION

### A. Overall Assessment

Bontempi et al. is the most relevant published precedent for FaceCheck and the strongest evidence yet that face photographs encode extractable systemic health information. The paper is rigorously executed, the limitations are flagged honestly, the model and code are open-sourced (notable for clinical AI), and the clinical-utility analysis goes well beyond a typical proof-of-concept. I would recommend the paper without reservation to anyone working on health AI from consumer-grade visual inputs, and as required reading for anyone in CSC 675 working on medical AI projects. Within FaceCheck specifically, I will cite it as both feasibility evidence (in the introduction) and as the primary contrast for differentiating contribution (in the related-work section).

### B. Personal Reflection

The most useful thing I learned from this paper is that the "face → systemic health" hypothesis is no longer a leap of faith — it has been empirically established at top-journal evidentiary standards. That changes how I should frame FaceCheck: not as a project that proposes the hypothesis, but as one that extends the hypothesis to a longitudinal, decomposed, healthy-user setting. A second methodological lesson surprised me: FaceAge transfers from a face-recognition backbone (rather than from generic ImageNet), implying that the 128-d identity embedding already encodes age-relevant features. If my LLM-prompted signal set ever proves insufficient, that same identity embedding could be reused as an auxiliary feature inside FaceCheck — a path I hadn't considered before reading the paper. The biggest open question for me is whether daily ΔFaceAge tracks meaningful health events on a day-to-day timescale, since FaceAge has only ever been tested cross-sectionally; that question is now an explicit hypothesis in my capstone's experimental design.

## References

[1] D. Bontempi *et al.*, "FaceAge, a deep learning system to estimate biological age from face photographs to improve prognostication: a model development and validation study," *The Lancet Digital Health*, vol. 7, no. 6, art. 100870, Jun. 2025, doi: 10.1016/j.landig.2025.03.002.

[2] A. Esteva, B. Kuprel, R. A. Novoa, J. Ko, S. M. Swetter, H. M. Blau, and S. Thrun, "Dermatologist-level classification of skin cancer with deep neural networks," *Nature*, vol. 542, no. 7639, pp. 115–118, Feb. 2017, doi: 10.1038/nature21056.

[3] H. Liu, C. Li, Q. Wu, and Y. J. Lee, "Visual Instruction Tuning," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.

[4] AIM-Harvard, "FaceAge open-source model and code repository," GitHub, 2025. [Online]. Available: https://github.com/AIM-Harvard/FaceAge.

[5] R. Poplin *et al.*, "Prediction of cardiovascular risk factors from retinal fundus photographs via deep learning," *Nature Biomedical Engineering*, vol. 2, pp. 158–164, 2018.
