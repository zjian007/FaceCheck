# Visual Instruction Tuning (LLaVA)

**Student Name:** Zhenxing (Eason) Jian
**Email:** zjian@depaul.edu

|  |  |
|---|---|
| **Article Title:** Visual Instruction Tuning | **Publication Date:** December 2023 (NeurIPS 2023, Oral; arXiv preprint April 17, 2023) |
| **Author(s):** H. Liu, C. Li, Q. Wu, Y. J. Lee | **Journal / Source:** *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 36, 2023; arXiv:2304.08485; open code at github.com/haotian-liu/LLaVA |

---

## Abstract

Liu et al. introduce LLaVA [1], the first work to extend instruction tuning to multimodal vision-language models by connecting a frozen CLIP ViT-L/14 encoder [6] to a Vicuna LLM [7] through a single linear projection and training on 158K image-grounded instruction-following examples bootstrapped from language-only GPT-4 [5]. The model scores 85.1% relative to GPT-4 on a synthetic multimodal benchmark and sets a new ScienceQA state of the art of 92.53% when ensembled with GPT-4 [1]. The paper is the canonical academic precedent for the prompted-VLM paradigm that my capstone — FaceCheck — relies on entirely.

## I. SUMMARY

### A. Overview of the Article

The paper [1] asks whether the instruction-tuning recipe that made language-only LLMs useful as assistants extends to images — whether the result follows free-form natural-language instructions over visual inputs generally. Prior multimodal models were either narrow (one task, e.g. VQA) or trained on web-scraped image-caption pairs that do not teach instruction following. The question is whether "ask a multimodal LLM to do task X in natural language" is a viable engineering paradigm. For FaceCheck — whose entire pipeline is a Claude call with a structured prompt — LLaVA [1] is the academic precedent that establishes the paradigm works.

### B. Key Findings & Methodology

LLaVA [1] combines three off-the-shelf components: a frozen CLIP ViT-L/14 encoder [6], Vicuna [7] (an instruction-tuned LLaMA variant) as the language backbone, and a trainable linear projection W mapping CLIP features into the LLM's embedding space. The authors prompt language-only GPT-4 [5] with COCO captions and bounding boxes to generate 158K instruction-following examples across three categories: conversation, detailed description, and complex reasoning [1]. Training has two stages: Stage 1 trains only W on 595K filtered CC3M pairs for feature alignment; Stage 2 fine-tunes W and Vicuna end-to-end on the 158K data while CLIP stays frozen [1]. LLaVA-13B reaches 85.1% of GPT-4's score on the authors' synthetic multimodal benchmark, and a LLaVA + GPT-4 ensemble sets a new ScienceQA SoTA at 92.53%; all code, weights, and data are released [1].

## II. CONTENT

### A. Critical Point 1 — Reinforce

LLaVA's [1] deepest contribution is paradigmatic, not benchmark-numeric. Before Liu et al. [1], whether a frozen vision encoder + frozen LLM + thin trainable adapter could follow open-vocabulary visual instructions was empirically open; after, it is settled and reproducible from public components. Every subsequent prompted-VLM service — Anthropic's Claude (which FaceCheck uses), GPT-4V [5], Gemini — is downstream of this paradigm. FaceCheck instantiates it twice through `AsyncAnthropic`: `services/vision.py` sends each preprocessed selfie with a structured prompt and parses a strict JSON response; `services/trend.py` reuses the same model in a multi-turn agentic loop with two callable tools. Neither module fine-tunes anything. Without Liu et al.'s evidence [1] that this paradigm produces reliable instruction following, my bet — extracting multiple named facial signals from one prompt to a closed VLM — would rest on much weaker footing.

### B. Critical Point 2 — Critique

LLaVA's 158K training instances [1] are produced by language-only GPT-4 [5] prompted with COCO captions and bounding boxes, with two structural costs: the model imitates GPT-4's textual style, and data quality is upper-bounded by GPT-4's caption-only reasoning. The authors' own follow-up LLaVA-1.5 [4] revises the data mixture and projector because the original data over-emphasized salient foreground objects and under-described layout, lighting, and texture — exactly the register FaceCheck operates in (eye redness, pallor, periorbital edema, cheek texture).

FaceCheck calls Anthropic's Claude, not LLaVA. The failure-mode link is structural, not direct: Liu et al. [1], [4] could diagnose and mitigate the synthetic-data weakness because their data and weights are open; I cannot, because Anthropic's training data and post-training recipe are not public. FaceCheck is one step *further* from the open-science posture LLaVA enabled, traded for Claude's much higher absolute capability. The consistency evaluation (same subject under two lighting conditions on the same day) is consequently my *only* probe for whether this weakness shows up for Claude in FaceCheck's register.

### C. Critical Point 3 — Extend

LLaVA's evaluation [1] centers on single-turn open-ended responses, judged by another LLM or by multiple-choice accuracy (ScienceQA). FaceCheck extends the paradigm along two axes Liu et al. [1] do not test.

First, structured output: `services/vision.py` asks Claude for a strict JSON object (Health Risk Score 1.0–10.0, named signals with severity, reasoning, recommendations), parsed by a tolerant `_extract_json` that handles raw, fenced, and embedded JSON. The input is single-class (faces), the output is machine-parseable, and reliability of structured fields matters more than fluency. FaceCheck's JSON-parse success rate is a direct empirical probe of this regime.

Second, agentic memory: `services/trend.py` is a multi-turn Claude tool-use loop — Claude receives daily history, may call `get_baseline_stats` or `get_signal_frequency` against SQLite, then emits a JSON decision, with a 4-turn cap and a deterministic fallback (`_detect_trend_rules`). Liu et al. [1] do not address multi-turn behavior or tool use over prior outputs, so FaceCheck's trend agent probes how far the paradigm transfers into agentic territory.

### D. Critical Point 4 — Critique

LLaVA [1], like nearly all instruction-tuned VLMs, answers with the same confident tone whether correct, wrong, or hallucinating, and reports no calibration metrics or abstention mechanism. FaceCheck inherits this almost unchanged: the Anthropic Messages API exposes `temperature` but no token-level log-probabilities, no calibrated confidence, and no native abstention, so when Claude returns a Health Risk Score of 7.5 I cannot distinguish high-confidence from confidently wrong. Current mitigations — the `/disclaimer` endpoint, the `_stub_analysis` fallback, and the `[agentic fallback]`-tagged rule fallback in `trend.py` — are graceful degradation, not calibration. The extension I will pilot is a self-consistency probe: call Claude on the same selfie three to five times with mild perturbations and treat score variance as proxy uncertainty. This is the temperature-disagreement trick applied through Claude's public API — the most defensible uncertainty signal achievable without fine-tuning a model I do not own.

## III. CONCLUSION

### A. Overall Assessment

LLaVA [1] is the canonical academic precedent for the prompted multimodal-LLM paradigm. The empirical contributions [1] — 158K dataset, two-stage recipe, 85.1% relative score, ScienceQA SoTA — matter less than the paradigmatic one: a frozen vision encoder [6], a frozen LLM [7], and a thin adapter compose into a general-purpose visual instruction-following model from off-the-shelf parts. The paper [1] is open-source, technically clear, and honest about its limitations, most of which LLaVA-1.5 [4] addresses. I would unconditionally recommend it to anyone building a prompted-multimodal-LLM application — especially anyone like me whose value depends on the paradigm transferring to a regime the paper did not directly test.

### B. Personal Reflection

The most useful framing this paper gave me is that FaceCheck is not "using AI on selfies"; it is "applying the visual instruction-tuning paradigm to a constrained-output health-monitoring task." That framing locates FaceCheck in a precise lineage — Esteva et al. [2] established that consumer photos carry diagnostic information, Bontempi et al. [3] with FaceAge established that those photos carry systemic health information, and Liu et al. [1] established the mechanism by which a foundation model can be prompted to extract it. It also sharpens FaceCheck's limitations along the LLaVA → Claude lineage: I traded LLaVA's open-data/open-weight transparency [1], [4] for Claude's higher capability and cannot diagnose Claude the way Liu et al. could diagnose their own model (Point B); the API gives no native calibration primitive (Point D); and the paradigm has only been validated for single-turn open-text outputs [1], whereas FaceCheck stretches it into structured JSON and agentic tool use (Point C). The open question — whether the self-consistency probe from Point D yields a usable confidence signal for Claude in the FaceCheck regime — is now an explicit experiment in my evaluation chapter.

## REFERENCES

[1] H. Liu, C. Li, Q. Wu, and Y. J. Lee, "Visual Instruction Tuning," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 36, 2023. [Online]. Available: https://arxiv.org/abs/2304.08485

[2] A. Esteva, B. Kuprel, R. A. Novoa, J. Ko, S. M. Swetter, H. M. Blau, and S. Thrun, "Dermatologist-level classification of skin cancer with deep neural networks," *Nature*, vol. 542, no. 7639, pp. 115–118, Feb. 2017, doi: 10.1038/nature21056.

[3] D. Bontempi *et al.*, "FaceAge, a deep learning system to estimate biological age from face photographs to improve prognostication: a model development and validation study," *The Lancet Digital Health*, vol. 7, no. 6, art. 100870, Jun. 2025, doi: 10.1016/j.landig.2025.03.002.

[4] H. Liu, C. Li, Y. Li, and Y. J. Lee, "Improved Baselines with Visual Instruction Tuning" (LLaVA-1.5), in *Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition (CVPR)*, 2024, pp. 26296–26306.

[5] OpenAI, "GPT-4 Technical Report," arXiv:2303.08774, 2023.

[6] A. Radford *et al.*, "Learning Transferable Visual Models From Natural Language Supervision" (CLIP), in *Proc. International Conference on Machine Learning (ICML)*, vol. 139, 2021, pp. 8748–8763.

[7] W.-L. Chiang *et al.*, "Vicuna: An Open-Source Chatbot Impressing GPT-4 with 90%* ChatGPT Quality," 2023. [Online]. Available: https://lmsys.org/blog/2023-03-30-vicuna/
