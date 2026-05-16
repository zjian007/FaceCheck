# Dermatologist-Level Classification of Skin Cancer with Deep Neural Networks

**Student Name:** Zhenxing (Eason) Jian
**Email:** zjian@depaul.edu

| | |
|---|---|
| **Article Title:** | Dermatologist-level classification of skin cancer with deep neural networks |
| **Author(s):** | A. Esteva, B. Kuprel, R. A. Novoa, J. Ko, S. M. Swetter, H. M. Blau, S. Thrun |
| **Publication Date:** | February 2017 |
| **Journal / Source:** | *Nature*, vol. 542, no. 7639, pp. 115–118 (DOI: 10.1038/nature21056) |

---

## Abstract

Esteva et al. fine-tune Inception v3 on 129,450 clinical photographs covering 2,032 skin diseases and benchmark the resulting network against 21 board-certified dermatologists on biopsy-proven test sets, achieving AUC 0.96 and 0.94 on two binary skin-cancer tasks and matching or exceeding individual expert performance. The paper is the canonical demonstration that consumer-grade photos plus deep transfer learning can reach clinical-grade visual diagnosis, and it underwrites the central premise of my capstone project — FaceCheck — that consumer photos are a tractable input for AI-driven health assessment.

## I. SUMMARY

### A. Overview of the Article

The paper asks whether a single end-to-end convolutional neural network can perform skin-cancer classification at the level of board-certified dermatologists, using only standard photographs as input rather than dermoscopy or histology. The motivation is that, if true, the result would enable smartphone-based skin-cancer triage and, more broadly, would establish that ImageNet-style transfer learning generalizes from natural-image classification to clinical visual diagnosis. The work matters because it is the first study to compare a deep network against a sizeable cohort of human experts on biopsy-proven skin lesions and to find the network competitive across the full sensitivity-specificity range; every subsequent paper on consumer-image medical AI cites it as the feasibility precedent.

### B. Key Findings & Methodology

The authors fine-tune Google's Inception v3 architecture (pre-trained on ImageNet, ~1.28 million natural images) on a curated dataset of 129,450 clinical dermatology images covering 2,032 distinct diseases organized as a tree taxonomy. The same network — without per-task specialization — is then evaluated on two binary tasks: keratinocyte carcinomas vs. benign seborrheic keratoses, and malignant melanomas vs. benign nevi. On biopsy-proven test images the CNN attains receiver-operating-characteristic AUC values of 0.96 and 0.94 respectively, and matches or exceeds every one of 21 board-certified dermatologists at their preferred sensitivity-specificity operating points. The authors further report that performance scales monotonically with training-set size and that t-SNE projections of the network's penultimate-layer activations reveal clinically meaningful clustering that the network was never explicitly told to learn. The headline conclusion is that a CNN trained on consumer-grade clinical photographs achieves dermatologist-level skin-cancer triage and is suitable as the engine for smartphone-based diagnostic apps.

## II. CONTENT

### A. Critical Point 1 — Critique: Curated test set understates real-world variance

The benchmark images are biopsy-proven, professionally photographed under controlled clinical conditions, and pre-filtered for diagnostic quality. In contrast, the smartphone-app deployment scenario the paper invokes will produce photographs with variable lighting, blur, framing, and skin-tone representation. Subsequent literature on dataset shift in dermatology AI [4][5] has repeatedly shown sharp accuracy drops under uncontrolled conditions, particularly for darker skin tones where the training data is thin. The result is that the paper's headline accuracy almost certainly overstates what end users would experience on their own phones. For my own capstone (FaceCheck), this critique is a direct cautionary tale: my evaluation must include a deliberately uncontrolled test set with diverse lighting and demographics from day one, because uncontrolled conditions are the deployment condition rather than an exception to it.

### B. Critical Point 2 — Critique: Closed dataset and reproducibility limits

The 129,450 training images were aggregated from 18 sources but never released publicly. Independent reproductions on open dermatology datasets such as HAM10000 [4] and the ISIC archive yielded materially lower accuracy on out-of-distribution dermatologies, which suggests that part of the headline performance is dataset-specific. This is a structural weakness rather than a methodological error — the authors acknowledge data-sharing constraints — but it limits the paper's status as a fully reproducible scientific result. FaceCheck side-steps this concern at the model layer by using a publicly accessible foundation model (Claude Vision) rather than a private fine-tuned CNN, but it inherits a related and arguably more difficult concern: the foundation model's pretraining data is itself opaque, so the locus of irreproducibility moves rather than disappears. My final report should be honest about this transfer.

### C. Critical Point 3 — Extend: From single-task single-photo to multi-signal longitudinal monitoring

The paper diagnoses one disease from one image at one point in time. FaceCheck extends this paradigm in three orthogonal directions, each of which the 2017 work does not address. **First**, multi-signal extraction: FaceCheck emits not a single class label but several named, separable signals (eye redness, periorbital edema, pallor, cheek texture, skin tone). **Second**, longitudinal trend detection: a 7-day rolling average and a 3-day rising-streak detector generate proactive alerts that no single classification can produce. **Third**, agentic memory: the system reasons over its prior outputs, with tool use to fetch baseline statistics and signal-frequency history, rather than treating each photo independently. Esteva et al. set the foundation; FaceCheck pushes the same foundation into a temporal, decomposed, and agentic setting that the original paradigm was not designed for.

### D. Critical Point 4 — Extend: Specialist CNN vs. general vision-language model

The architectural choice — a supervised CNN fine-tuned on labeled medical data — was state-of-the-art in 2017 but is no longer the only option. FaceCheck uses a frozen multimodal LLM with engineered prompts, trading supervised accuracy for flexibility (any signal expressible in language) and zero training cost. The interesting open question is whether this trade is favorable in absolute terms. My evaluation plan — consistency across repeated photos of the same subject, accuracy on a labeled binary "healthy vs. unhealthy" set, and beating a naive constant predictor — is essentially Esteva's evaluation framework adapted to the LLM-prompting era. The empirical comparison itself becomes a research contribution that the 2017 paper makes possible.

## III. CONCLUSION

### A. Overall Assessment

Esteva et al. (2017) remains, nine years later, the canonical demonstration that a deep network trained on consumer photos can reach dermatologist-level diagnostic accuracy. Its limitations — single-task scope, cross-sectional design, closed-data reproducibility, and reliance on supervised CNN architecture — are all real, but they define the frontier rather than undermining the result. I would unconditionally recommend the paper to anyone working on medical AI for imaging, and especially to anyone proposing a consumer-grade medical AI system: it is the precedent every such project must engage with, either as feasibility evidence, as evaluation template, or as conceptual foil. For FaceCheck it is all three.

### B. Personal Reflection

Reading this paper carefully shifted how I think about FaceCheck's contribution. Before reading it I had loosely framed FaceCheck as "AI on selfies for health monitoring," which is essentially Esteva's headline claim. After reading it, I see that the genuinely new contribution lies not in the input modality (Esteva already established that) but in the three extensions covered in Critical Points 3 and 4: temporal aggregation, multi-signal interpretability, and substituting prompted vision-language models for fine-tuned specialists. The paper also imposed a useful discipline on me: any claim FaceCheck makes about clinical relevance must be evaluated against expert judgment, not just against itself, and the evaluation must be on uncontrolled photos. The biggest open question the paper raised for me is whether the evaluation methodology that worked for a closed-class CNN can transfer cleanly to an open-vocabulary, prompted LLM — that question is now central to my capstone's experiment design.

## References

[1] A. Esteva, B. Kuprel, R. A. Novoa, J. Ko, S. M. Swetter, H. M. Blau, and S. Thrun, "Dermatologist-level classification of skin cancer with deep neural networks," *Nature*, vol. 542, no. 7639, pp. 115–118, Feb. 2017, doi: 10.1038/nature21056.

[2] D. Bontempi *et al.*, "FaceAge, a deep learning system to estimate biological age from face photographs to improve prognostication: a model development and validation study," *The Lancet Digital Health*, vol. 7, no. 6, art. 100870, Jun. 2025, doi: 10.1016/j.landig.2025.03.002.

[3] H. Liu, C. Li, Q. Wu, and Y. J. Lee, "Visual Instruction Tuning," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.

[4] P. Tschandl, C. Rosendahl, and H. Kittler, "The HAM10000 dataset: a large collection of multi-source dermatoscopic images of common pigmented skin lesions," *Scientific Data*, vol. 5, p. 180161, 2018.

[5] A. S. Adamson and A. Smith, "Machine learning and health care disparities in dermatology," *JAMA Dermatology*, vol. 154, no. 11, pp. 1247–1248, 2018.
