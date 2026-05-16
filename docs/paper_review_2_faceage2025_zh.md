# 论文评述：FaceAge — 一种基于深度学习从面部照片估计生物年龄以改善预后判断的系统

**评述人：** 简振兴（Eason Jian）— zjian@depaul.edu
**课程：** CSC 675 — 人工智能毕业项目，DePaul 大学，2026 年春季学期
**项目：** FaceCheck — 基于人工智能的每日面部生物标志物健康预警系统
**评述论文：** Bontempi, D., *et al.* (2025). "FaceAge, a deep learning system to estimate biological age from face photographs to improve prognostication: a model development and validation study." *The Lancet Digital Health*.

## 摘要

Bontempi 等人（2025）提出了 FaceAge——一个直接从面部照片估计生物年龄的深度学习系统，并证明该估计在癌症患者的预后判断中具有独立的预测价值。本评述首先概括作者的训练流程（基于 ResNet 主干网络的回归器，前置 U-Net 面部分割模块；在 IMDb-Wiki 数据集中 56,304 张推定健康人群面部图像上训练，并在两家机构的 6,196 名癌症患者上进行验证），及其核心发现（癌症患者的 FaceAge 平均比实际年龄大 4.79 岁；FaceAge 是总生存期的独立预测因子；FaceAge 与医师估计相结合显著提高生存预测的判别能力）。随后我从 FaceCheck 视角提出四点主要观点。FaceAge 是 FaceCheck 已发表文献中最近的"近亲"，为 FaceCheck 的核心前提提供了最强的实证支持，但在信号粒度、时间尺度和目标人群三个维度上与 FaceCheck 存在根本差异——这三项差异正是我的项目所占据的贡献空间。

**关键词：** 生物年龄、深度学习、面部照片、预后判断、生物标志物、多模态健康 AI、FaceCheck。

## I. 引言

FaceCheck 建立在一个实证主张之上：面部照片所编码的全身性健康信号超出普通观察者所能直接看到的范围。直到最近，这一主张除皮肤病学之外几乎都属于推测性质。Bontempi 等人（2025）是首篇在顶级临床期刊上严格检验该主张（不止于皮肤疾病）并将结果临床化操作的同行评审论文。我之所以选其作为"近期工作"参考文献，是因为它是 FaceCheck 最近的已发表先例——相同的输入模态（一张面部照片）、相同的假设类（面部 → 全身性健康）、相同的深度学习范式、相同的转化目标——且阅读它有助于我厘清 FaceCheck 从既有研究继承了什么、又在何处偏离。

## II. 论文摘要

**研究目标。** 作者旨在从单张面部照片估计生物年龄，并证明该估计携带独立于实际年龄的、对癌症患者预后具有预测价值的信息。

**研究方法。** FaceAge 模型是一个基于 ResNet 主干网络的深度卷积回归器，前置 U-Net 面部分割模块用于裁剪与对齐人脸区域。回归器以 IMDb-Wiki 库中 56,304 张 60 岁以上推定健康人群的面部照片作为训练数据，目标是预测实际年龄。初始验证使用 UTKFace 数据集中的 2,547 张照片。临床效用研究使用了来自荷兰 Maastro 诊所与美国 Brigham and Women's 医院的 6,196 名癌症患者，每人均在治疗起始时点附近留有照片。FaceAge 与实际年龄之差——论文中称为 delta-age——是关注的主要特征。

**研究发现。** 三项结果尤为突出。其一，模型在健康验证集上达到约 4.6 岁的平均绝对误差，与既往的"面部年龄估计器"相当。其二，癌症患者的 FaceAge 平均比实际年龄大 4.79 岁（p < 0.001）——患者看上去比实际年纪老的程度随疾病状态系统性地变化。其三，在调整实际年龄、性别和疾病分期之后，FaceAge 在多个癌症队列中均是总生存期的独立预测因子；FaceAge 与医师预后估计相结合能显著提高判别能力。作者还在 GitHub（AIM-Harvard/FaceAge）开源了模型权重与推理代码——这在临床 AI 研究中并不常见，值得肯定。

## III. 批判性分析

**第一点：强化 FaceCheck 的前提；同时质疑其设计。** FaceAge 是迄今最强的"面部照片编码具有临床意义的全身性健康信息"实证证据，直接强化了 FaceCheck 的研究问题。然而 FaceAge 将所有信息坍缩为单一的学习标量（delta-age）——一个黑箱但精确的信号——而 FaceCheck 将相同模态分解为可命名、可解释的生物标志物（眼红、面色苍白、面颊纹理、肤色、眼袋等）。这种取舍是真实存在的：单一学习标量可能捕捉到任何"人为命名的信号集合"都无法恢复的方差，但它对用户而言除了"你今天看上去更老了"之外没有任何可执行的含义。FaceCheck 的设计选择主要是出于"对非临床用户的实用价值"的考虑，而非精度上的优势。我的最终报告应当对这种取舍坦诚以待，而非声称优越。

**第二点：人口统计学偏倚与验证缺口。** 训练语料（IMDb-Wiki、UTKFace）以西方、专业摄影的面部为主，临床队列也以白人为主。Bontempi 等人对此局限明确加以标注。FaceCheck 继承了一项相关但不同的人口学顾虑：它依赖于一个训练分布更广泛但更不透明的通用视觉-语言模型。对我评估方案的启示是明确的：一致性与精度必须在**有意为之的多样化测试集**上度量，而非仅在开发者本人或就近的校园志愿者照片上度量；任何报告指标都应按人口学子群进行分层——这在 FaceAge 对该问题展现出的透明度之后已成为基础要求。

**第三点：横断面设计——定义 FaceCheck 价值的时间空白。** FaceAge 的所有论断均基于"每位患者在单一时点的单张照片"。论文未度量同一个体的 FaceAge 在数日或数周间的变化，亦未将 FaceAge 的纵向轨迹与临床事件相关联。FaceCheck 恰好瞄准这一空白：每天一张自拍、7 天滚动均值、3 天连续上升检测器。FaceAge 隐含但从未提出的研究问题——*每日 ΔFaceAge 是否携带超越单一快照的预测价值？*——正是我的项目核心所在。因此，FaceAge 最佳的理解方式是：FaceCheck 的"横断面祖先"，而纵向化的推广是真正的新疆域。

**第四点：人群不匹配需谨慎对待。** FaceAge 最强的结果是针对接受积极治疗的癌症患者进行临终预后判断。FaceCheck 的目标用户则是进行日常监测的总体健康成年人。能够区分"本月癌症高风险者"与"治疗稳定者"的信号未必能迁移到"今日感觉良好"与"即将发生急性事件"之间的区分。这并非 FaceAge 自身的问题——论文对其适用范围阐述清楚——但对任何引用其作为可行性证据的项目都构成关键警告。我报告的"局限性"章节将明确指出：FaceAge 的临床验证不能整体地迁移到 FaceCheck 的"健康用户"场景，而 FaceCheck 的评估方案——20 张照片的有标签集、五名以上测试者的可用性研究——的设计正适合其自身人群，而不是借用 FaceAge 的临床信心。

## IV. 对毕业项目的启示

FaceAge 为 FaceCheck 提供了三项具体支持。其一，它是核心研究问题最强的实证支撑，且发表于顶级临床期刊——是 FaceCheck 引言与动机段落的有力素材。其二，作者的开源发布意味着我可将 FaceAge 作为一个可获得真值的辅助信号与 FaceCheck 自身的提示信号并行运行，既为 LLM 输出提供合理性核查（FaceCheck 报警时 FaceAge 是否同意？），也为我的一致性研究提供基准。其三，FaceAge 的弱点——单一标量、横断面、癌症队列——恰恰勾勒出 FaceCheck 所占据的贡献空间：多信号、纵向、健康用户。在最终报告中清晰阐述这一对照，是文献综述所赋予的最重要的论述决策。

## V. 结论

Bontempi 等人（2025）是 FaceCheck 最相关的已发表先例，也是迄今最强的"面部照片携带可提取的全身性健康信息"的证据。FaceCheck 在工程意义上并非 FaceAge 的继任者——架构、信号设计、目标人群均不同——但在研究脉络上是其继任者：从横断面黑箱标量到纵向多信号可解释监测器。我的最终报告将引用 FaceAge 作为可行性证据与差异化对照的双重角色，并在实验章节中以开源 FaceAge 模型作为基准信号。

## 参考文献

[1] D. Bontempi *et al.*, "FaceAge, a deep learning system to estimate biological age from face photographs to improve prognostication: a model development and validation study," *The Lancet Digital Health*, 2025.

[2] A. Esteva, B. Kuprel, R. A. Novoa, J. Ko, S. M. Swetter, H. M. Blau, and S. Thrun, "Dermatologist-level classification of skin cancer with deep neural networks," *Nature*, vol. 542, no. 7639, pp. 115–118, Feb. 2017, doi: 10.1038/nature21056.

[3] H. Liu, C. Li, Q. Wu, and Y. J. Lee, "Visual Instruction Tuning," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.

[4] AIM-Harvard, "FaceAge open-source model and code repository," GitHub, 2025. [Online]. Available: https://github.com/AIM-Harvard/FaceAge.

[5] R. Poplin *et al.*, "Prediction of cardiovascular risk factors from retinal fundus photographs via deep learning," *Nature Biomedical Engineering*, vol. 2, pp. 158–164, 2018.
