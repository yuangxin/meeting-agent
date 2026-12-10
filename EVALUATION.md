# 长会议评测

三场英文长会议各 15 题。每场包含事实查询 4 题、多条件整合 4 题、归纳 3 题、语义改写 2 题、未披露信息 2 题。题型按主要意图划分，部分问题共享证据。每场独立检索。转写稿是固定输入，不测语音识别准确率。

|会议|问题、参考答案和证据时间段|纪要核对表|
|---|---|---|
|英伟达 FY2026 Q4|[15 题](evaluation/bench-nv.json)|[核对表](evaluation/nvidia-fy2026-q4-rubric.json)|
|AMI EN2006a|[15 题](evaluation/bench-ami.json)|[核对表](evaluation/ami-en2006a-rubric.json)|
|Seattle 市议会|[15 题](evaluation/bench-sea.json)|[核对表](evaluation/seattle-2025-07-29-rubric.json)|

题集由已有标注和按转写稿整理的新题组成，尚未经过独立人工全量审核。三场都用于开发，结果适合回归检查，不能代表未见会议表现。重新转写后应抽查时间对齐。参考答案和核对表只供评分使用。

## 七项指标

|模块|指标|计算方式|
|---|---|---|
|检索|Recall@10|把标注时间段映射为相交的转写片段，前十名命中的不同标注片段数除以全部标注片段数。相同信息出现多次时可能低估实际可答性。|
|检索|MRR@10|首个相关片段排名的倒数，前十未命中记零，逐题平均。|
|问答|回答正确性|使用 RAGAS 0.4.3 FactualCorrectness 的事实 F1，比较回答与参考答案的事实。没有使用带嵌入相似度的 AnswerCorrectness 算子。|
|问答|Faithfulness|RAGAS 检查回答中的陈述有多少能由实际送入模型的上下文支持。|
|引用|Citation Accuracy|逐题计算支持回答的引用占比，无引用记零。程序另查会议归属、片段 ID 和原文一致性。该指标不衡量引用是否齐全。|
|纪要|Key Point Recall|核对表中完整且正确出现的内容项占比。排除引用检查和缺失字段约束。复合要点漏掉一部分即不计分。|
|纪要|Factual Accuracy|裁判将已保存纪要拆成去重事实，对照全场转写核验，支持数除以事实总数。保留理由和证据 ID。|

检索固定使用首轮混合排序，关闭额外探测和重排。问答走实际接口，可扩搜并补上下文。前五项在 39 道有答案题上逐题平均。问答、引用和纪要由独立 Qwen 各评三遍，先在同一题或同一场内平均。纪要总体为三场等权平均。六道未披露题另报多数票正确拒答数。重复评分用于观察波动，不能当成独立样本。缺测时只显示完成数。

## 复现

按 README 安装并配置应用，在同一环境安装评测依赖。导入三场录音并生成纪要，从本地 /api/history 取得记录 ID。下列命令在仓库根目录执行。rank 使用本地向量模型，首次可能下载权重。问答会调用 DeepSeek，评分会向百炼发送评测材料，包括纪要核验所需的完整转写，按用量计费。仅使用可授权处理的材料。

```powershell
python -m pip install "ragas==0.4.3" openai instructor
$ids = @{ nv="英伟达记录ID"; ami="AMI记录ID"; sea="Seattle记录ID" }
foreach ($n in "nv","ami","sea") {
  python evaluation/benchmark.py rank $n $ids[$n]
  python evaluation/run_product.py --dataset evaluation/bench-$n.json --record-id $ids[$n] --use-dashscope --output output/b-$n.json
  python evaluation/benchmark.py notes $n $ids[$n] --use-dashscope
}
python evaluation/benchmark.py report
python -m unittest discover -s evaluation -p test_benchmark.py
```

查看 output/scores.md 总表。rank 文件保留候选排序和证据标签，b 文件保留真实回答、引用、裁判理由与拒答结果，notes 文件保留每轮遗漏项和逐事实证据。audit.json 汇总有答案题。原始文件含会议内容，仅保存在本地。相同输入可重跑未完成的评分。更换题集、会议或配置前归档对应输出，避免混用。

人工复核建议每场抽查至少三道题，另查全部争议题、错误拒答和纪要中缺少支持的数字、负责人及日期。记录题号、原文位置、裁判结论和人工意见。自动分与人工修订分应分开报告。
## 如何读实测结果

[逐题分数与纪要三轮明细](evaluation/results.md)只公开题号、得分与计数。三场纪要分别核对 4、4、5 个内容项。全部命中只表示这 13 项被覆盖。不同轮次拆出的事实数量不同，事实准确率是轮次及会议等权平均。

英伟达 nv1 的实际回答包含 680 亿美元和同比增长 73%，与参考答案的两个核心事实一致，但三轮事实 F1 分别为 0、0.5、0。参考答案较短、回答包含额外事实、语言差异和裁判拆分波动都可能影响分数。保留原始结果，事实 F1 不宜解释为答对题目的比例。nv8 则出现真实遗漏，首轮前十没有命中标注证据，回答未完整说明回购优先级。

运行 report 同时生成 output/details.md，可用于逐题核查。公布的分数为自动评测，抽查意见没有改写原分。
