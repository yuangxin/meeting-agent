# 英伟达长会议评测

[逐题得分](evaluation/results.md) · [题集与证据时间段](evaluation/bench-nv.json) · [校准参考答案](evaluation/nv-references.json) · [纪要核对表与官方逐字稿](evaluation/nvidia-fy2026-q4-rubric.json)

选用约 67 分钟的 NVIDIA FY2026 Q4 业绩电话会。30 道题包括事实查询 8 道、多条件整合 7 道、归纳 6 道、语义改写 5 道和未披露信息 4 道。固定转写稿和产品回答。标准答案只在评分时使用。

## 评分方法

|指标|计算方式|
|---|---|
|Recall@10|把标注时间段映射到相交的转写片段。前十名命中的不同标注片段数除以全部标注片段数。|
|MRR@10|第一条相关片段的排名取倒数，前十未命中记零。检索指标均取首轮混合排序，问答仍可扩搜和补充相邻原文。|
|Context Coverage|最终上下文命中的证据组数除以全部证据组数，每组命中任一片段即可。取产品报告 summary.context_coverage，单独展示。|
|事实 F1|使用 RAGAS 0.4.3 FactualCorrectness，保留双向事实判断和 F1 公式，自定义裁判提示词。正式分数读取 nv-context-f1.json。|
|Faithfulness|RAGAS 核验回答中的陈述有多少能被实际送入生成模型的原文支持。|
|Citation Accuracy|核对会议、片段 ID 和原文，再计算支持回答的引用占比。可回答题无引用记零。|
|Key Point Recall|核对营收、股权激励口径、H200 对华销售和活动安排四个要点。完整覆盖才计分。|
|Factual Accuracy|将纪要拆成独立事实，对照完整转写核验，计算有证据支持的比例。|

检索、上下文、问答和引用各列分别在 26 道有答案题上等权平均。四道未披露题单独统计正确拒答。语义评分使用百炼 qwen3.7-plus 重复三轮，先逐题平均，拒答取多数票。纪要对同一份内容核验三遍后平均。

## 事实 F1 校准

以季度营收题为例，参考答案明确写出公司、财年、金额、同比增速及原文确认的增速变化。裁判在拆分和核验事实时可以读取会议背景与问题，用于解析主语、期间和术语。允许等价翻译、单位换算和合理舍入，保留预测、实际值和不确定性的区别。问题本身不能充当证据。

[裁判实现](evaluation/nv_context_f1.py)使用 nv-references.json 作为 26 道题的正式参考答案。F1 衡量回答与参考事实的匹配程度，额外细节即使有原文支持，也可能降低分数。可结合忠实度和逐题引用判断。

原题 nv1–15 在查看部分回答后校准了参考答案和评分提示词。新增题 nv16–30 在生成回答前固定问题、参考答案和证据，沿用同一评分规则。两组各有 13 道可回答题、2 道未披露题。本轮使用 LangChain 检索链为全部 30 题重新生成回答，每题独立评分三轮。26 道可回答题均重新计算首轮检索指标和校准事实 F1。裁判对同一份纪要重新核验三轮。两组来自同一会议，新增题只能检验同场新问题的表现。没有独立盲测或全量人工复核。纪要要点只有四项。

[检索评测](evaluation/compare_retrieval.py) 的 measure 统一计算正式报告与各对比方案的指标。排名按片段 ID 保留首次出现后截取前 K 条。Recall@K 的分母为所有标注片段去重后的数量。Group Recall@K 的分母为证据组数。例如两组各含三个不同片段，前十各命中一个，Recall@10 为 2/6，Group Recall@10 为 2/2。all_evidence_at_10 表示前十命中全部组，all_evidence 表示最终上下文覆盖全部组。无证据组的题不计入这些均值。

## 复现

按 [README](README.md) 配置应用并导入同一场会议，生成纪要。从本地 /api/history 取得记录 ID。在项目根目录使用同一 Python 环境运行。问答和评分会调用付费服务，纪要核验会将完整转写发送给百炼。请使用获准处理的材料。

```powershell
python -m pip install "ragas==0.4.3" openai instructor
$id = "替换为本地记录ID"
python evaluation/benchmark.py rank nv $id
python evaluation/run_product.py --dataset evaluation/bench-nv.json --record-id $id --use-dashscope --output output/b-nv.json
python evaluation/benchmark.py notes nv $id --use-dashscope
python evaluation/nv_context_f1.py
python evaluation/nv_report.py
```

已有相同输入的完整结果时，只需最后一步，本地汇总不调用模型。查看 output/nv-scores.md 和 output/nv-results.md。逐轮事实、判断理由和分数保存在 output/nv-context-f1.json。通用脚本的基础 F1 不参与正式汇总。更换输入前请归档输出，并核对重新转写后的时间对齐。重新生成回答或评分时结果可能波动。

## 可选检索实验

使用同一入口对比检索方案。第一条使用上面的正式题集与记录 ID。第二条使用固定片段编号的实验题集及其指定的本地记录，对比 BM25、向量、混合、加权融合与邻域扩展。两条命令默认不生成回答。仅在第二条追加 --qa 才会调用付费问答与裁判。实验输出独立保存，不参与首页成绩。

```powershell
python evaluation/compare_retrieval.py evaluation/bench-nv.json --record-id $id --output output/retrieval.json
python evaluation/compare_retrieval.py --nvidia --output output/methods.json
```
