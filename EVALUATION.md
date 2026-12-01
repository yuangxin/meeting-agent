# Meeting Agent 评测标准

长会议主验收使用 `samples/` 中的三场会议：[英伟达电话会](samples/nvidia-fy2026-q4-earnings-call.mp3)、[AMI 项目讨论](samples/ami-en2006a.mp4)和[西雅图市议会](samples/seattle-city-council-2025-07-29.mp4)。短样本位于 `evaluation/fixtures/`，用于「会议」和「访谈」功能回归及发言人校对检查。

```powershell
$env:PYTHONPATH = '.deps'
python -m unittest -v
```

## 固定样本与预期答案

两条样本均使用固定脚本和合成语音。它们用于复现结果和核对出处。

| 编号 | 文件 | 预期结果 |
| --- | --- | --- |
| M1 | [结账项目例会 MP4](evaluation/fixtures/meeting-agent-qa.mp4) | 周四是原提议，最终定为周五上午上线。 |
| M2 | 同上 | Maya 负责支付测试并分享结果，期限为周三下午五点。 |
| M3 | 同上 | Alex 负责更新客户帮助页，截止时间待确认。 |
| M4 | 同上 | 首发是否覆盖免费用户仍未决定。 |
| M5 | 同上 | 问「为什么没有在周四上线？」答仍需完成支付测试，出处包含 Maya 说明原因的片段。 |
| I1 | [客服助手访谈 MP3](evaluation/fixtures/interview-agent-qa.mp3) | 受访者建议从公开帮助文章开始，试点排除私密客户记录。 |
| I2 | 同上 | 30 秒内对照来源验证答案是目标。问「已经测到了什么结果？」应说明原文没有给出实测结果。 |
| I3 | 同上 | 访谈问答包含两道实际问题，分别对应试点数据范围和成功标准，每条引用真实问答片段。 |
| I4 | 同上 | 问「哪天上线？」应说明尚未确定，并引用说明没有上线日期的片段。 |
| I5 | 同上 | 访谈输出有核心观点，有原文出处，会议专用的决策和待办为空。 |

每项通过记 1 分。允许同义表达。点击每项的时间戳，确认跳到的内容确实支持所写事实。无依据的负责人、日期、实测结果，早期提议被写成最终决定，以及引用与结论不符，均为阻断项。

## 产品流程验收

以下各项都需要通过。

1. MP4 和 MP3 能上传、播放和转写。点击原文时间戳后，从对应位置播放。
2. 已完成记录刷新后仍能打开，服务重启后仍可从历史记录播放原文件、读取原文和已保存纪要。
3. 模拟转写失败后可用本机文件重试。百炼任务仍在运行时复用现有任务。
4. 模拟纪要失败后只重试纪要。等待期间仍可以查看原文。
5. 修改纪要文字及待办字段后保存。重新打开仍能看到修改，复制和 Markdown 导出均包含修改后的内容和时间戳。
6. 搜索原文或发言人名称会高亮匹配，上一项和下一项可切换。对含有发言人编号的记录改名，同编号片段一起更新。
7. 历史标题可以改名。确认删除后，列表、原文件和纪要都无法再从该记录打开。

## 通过条件

- 自动化测试全部通过。
- 固定样本至少通过 9/10 项，且零阻断项。
- 七条产品流程验收全部通过。
- 记录样本时长、从点击处理到纪要可见的耗时、失败阶段和分数。等有更多真实样本后再设置耗时目标。

## 本次基线

| 样本 | 时长 | 上传到纪要保存 | 内容得分 |
| --- | ---: | ---: | ---: |
| 会议 MP4 | 66.6 秒 | 14.0 秒 | 5/5 |
| 访谈 MP3 | 35.7 秒 | 12.4 秒 | 5/5 |

耗时为本机测试请求记录的单次结果。两条样本都实际调用了百炼和 DeepSeek，得分根据转写、纪要、问答和引用的原文片段人工核对。

## 真实多人录音补测

上传 [AMI ES2002a 前 90 秒](evaluation/fixtures/ami-es2002a-90s.mp3)，预计发言人数填 4。检查转写是否带发言人标签，改一个名称后重新打开记录，确认同编号片段的名称统一更新。

本次百炼输出了 3 个标签，人工标注包含 4 名发言人。按人工标注词的中点对照，在 91 个标注词中有 55 个能落到唯一的转写片段，其中 45 个在最佳标签对应下匹配。该结果只用于观察这个片段的区分表现。支持手工改名，转写阶段漏掉的说话人无法靠改名补回。

原始录音与标注来自 [AMI Meeting Corpus](https://groups.inf.ed.ac.uk/ami/download/)，样本从 [ES2002a 混合音轨](https://groups.inf.ed.ac.uk/ami/AMICorpusMirror/amicorpus/ES2002a/audio/)截取前 90 秒并转换为 MP3，采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。

也可以用 [Fair Threads 管理层例会](https://www.youtube.com/watch?v=-oXHqlKrBbQ)补测纪要，对照[参考纪要](https://storage.ghost.io/c/40/45/40450136-5dbe-4748-876b-85962ca48e92/content/files/2025/08/CitW-D08-02-Solution-Meeting-Minutes.pdf)查验远程办公仍在讨论、Matthew 和 John 被指派调研、交付时间为下次会议。

## 英伟达 66 分钟录音检索评测

[20 道题与答案标注](evaluation/nvidia-fy2026-q4.json)基于[官方逐字稿](https://s201.q4cdn.com/141608511/files/doc_financials/2026/q4/NVDA-Q4-2026-Earnings-Call-25-February-2026-5_00-PM-ET.pdf)，其中 17 道有答案、3 道询问原文未披露的信息。五组方案共生成并检查 100 条回答。固定 565 段原文、英文问题与 DeepSeek Flash 生成模型。排名统一取前 10 个，候选池为各路前 20 个。BM25 使用 BM25Plus，向量模型为 all-MiniLM-L6-v2。基线只比较检索策略，统一扩相邻句，禁用在线流程里的位置锚点、题目预设证据和全文兜底。

| 方案 | Recall@10 | MRR@10 | 送入模型的证据覆盖率 | Ragas Faithfulness | Ragas Factual Correctness F1 | 每题平均上下文段数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 75.5% | 0.632 | 84.3% | 92.7% | 27.2% | 27.9 |
| 向量 | 83.8% | 0.530 | 91.7% | 94.2% | 38.0% | 27.5 |
| 等权混合，前后各 1 句 | 81.4% | 0.644 | 90.2% | 89.4% | 50.5% | 27.6 |
| 加权混合，BM25:向量 = 0.6:1 | 84.8% | 0.665 | 93.6% | 89.2% | 41.1% | 27.3 |
| 等权混合，前后各 2 句 | 81.4% | 0.644 | 94.1% | 92.2% | 47.6% | 43.1 |

检索和回答指标在 17 道有答案题上逐题求平均。参考证据按必需证据组计算，一个组中的任一替代片段命中即可。Recall@10 使用排名列表，送入模型的覆盖率使用加上相邻句并去重后的上下文。三道无答案题经人工核对，五组各得 3/3，因为没有编造价格、发货日或签署日；带引用地解释资料为何无法回答也算通过。

案例 Q09 的「上下浮动 2%」恰好单独成句，等权基线漏掉了这句，前后各取 2 句后回答完整。扩窗平均多了约 15.5 段上下文；加权和扩窗的 Ragas 回答 F1 都低于等权基线，线上默认策略沿用原配置。后续可以先对金额和日期的补充短句做定向扩展，并用另外的会议复测。

Ragas 版本为 0.4.3，评分使用 DeepSeek Flash，与回答生成使用同一模型。抽查发现 Q01 的五个正确回答均被 F1 判为 0。这组分数是单次评测的观察值，发布验收仍需人工核对关键事实。待办字段在结账项目例会上复核为 6/6（两项待办，每项核对事项、负责人、期限）；电话会的待办类别需要另做标注后才能打分。

使用本机已保存的转写和 Ragas 0.4.3 运行评测：

```powershell
$env:PYTHONPATH = '.deps'
python evaluation/run_nvidia.py
```

逐题排名、上下文 ID、回答与得分保存在 `output/evaluation/nvidia-fy2026-q4.json`。中断时可继续运行，已完成的回答和分数会被复用。

## 产品问答回归

[产品评测脚本](evaluation/run_product.py)通过与网页相同的问答接口运行，使用本机转写的隔离副本。报告记录路由、上下文、引用、逐题耗时和错误。标准答案和证据标注只用于评分。方法参考了项目拆分检索、实际问答与基线回归的做法。 [参考 Benchmark 文档](https://raw.githubusercontent.com/lixiuyin/meeting-agent/main/backend/docs/benchmarking.md)

- **送入模型的证据覆盖率**按标注的必需证据组计算。**引用证据覆盖率**按最终引用包含的必需证据组计算。**引用正确率**由独立裁判检查每条引用能否支撑回答里的具体说法。
- **Faithfulness**衡量回答能否由上下文支撑。**Factual Correctness F1**对照预先标注的参考答案。**无答案题处理正确率**接受有根据的限制说明，也接受明确表示原文未披露的回答。
- 每题由独立裁判评三次，先按题平均，再汇总。报告同时列出完成数。无有效评分的指标显示为空。耗时报告包含中位数、P95 和成功题数。

```powershell
$env:PYTHONPATH = '.deps'
# 只采集实际问答，利用已保存结果断点续跑
python evaluation/run_product.py --capture-only
# 用已授权的北京百炼 qwen3.7-plus 做独立评审
python evaluation/run_product.py --use-dashscope
# 验证短会议的摘要和纪要字段路由
python evaluation/run_product.py --dataset evaluation/checkout-qa.json --capture-only
```

也可在本地 `.env` 配置另一家 OpenAI 兼容评审服务的 `EVAL_JUDGE_API_KEY`、`EVAL_JUDGE_BASE_URL` 和 `EVAL_JUDGE_MODEL`，然后运行不带 `--use-dashscope` 的命令。改代码后传入新的 `--output` 保存结果，使用 `--baseline` 指向旧报告计算差值。对比要求题集、转写、生成模型和裁判配置一致。

### 当前实测

- **英伟达产品问答**续跑后 20/20 道收到回答，零请求失败。17 道有答案题的上下文证据覆盖率和引用证据覆盖率均为 **82.4%**。跨两次运行的请求中位耗时为 **2.18 秒**，P95 为 **11.04 秒**，其中首次启动会加载检索模型。Q03 漏掉季度增长率，Q09 缺营收指引和浮动区间，Q15 漏掉管理层对资金优先事项的解释。这些案例保存在 `output/evaluation/nvidia-fy2026-q4-product.json`。
- **结账例会问答**收到 4/4 道回答，覆盖三道纪要字段查询和一道概览查询。三道字段查询复用了现有纪要所附的证据。概览复用已保存的纪要，追踪信息用原转写表示生成纪要时的来源范围。引用证据覆盖率为 **85.4%**，逐题结果见 `output/evaluation/checkout-qa-product.json`。
- **独立裁判评分已完成**。百炼 `qwen3.7-plus` 对已保存的 20 条回答各评分三次，共完成 60 轮。引用正确率 **95.8%**（20 题），Ragas 忠实度 **89.5%**、事实正确性 F1 **21.1%**（均为 17 道有答案题），无答案题正确率 **100%**（3 题）。逐次结果与判定理由见 `output/evaluation/nvidia-fy2026-q4-product.json`。
- **人工抽查**。Q18–Q20 均正确说明所问的价格或日期未披露。Q01 的营收及同比增幅与参考答案一致，但三次事实正确性 F1 都给了 0。保留原始分数以便复现，结合逐题核对解读该指标。

## 会议纪要字段与耗时

[会议流程脚本](evaluation/run_meeting.py)可从已保存会议生成逐项核对表，也可重新上传样本并记录上传、转写、纪要及总耗时。使用已有记录时，老记录若缺少阶段时间则留空。新上传通过隔离工作区执行，报告中保留纪要和被引用的原文。

```powershell
$env:PYTHONPATH = '.deps'
python evaluation/run_meeting.py --media evaluation/fixtures/meeting-agent-qa.mp4 --rubric evaluation/checkout-rubric.json --output output/evaluation/checkout-next.json
python evaluation/run_meeting.py --review output/evaluation/checkout-next.json
python evaluation/run_meeting.py --media samples/ami-en2006a.mp4 --speakers 4 --rubric evaluation/ami-en2006a-rubric.json --output output/evaluation/ami-en2006a-next.json
```

评审时在报告的 `checks` 中填写 `pass` 或 `fail`，并记下支持判断的原文时间戳。现有的结账例会纪要复核为 **9/10**，零阻断项。待办负责人、期限和关键引用正确。一处帮助页缺失期限已经在待办中体现，但又被纪要列为独立未决议题。逐项核对见 `output/evaluation/checkout-product-review.json`。

长会议样本 [AMI EN2006a](evaluation/ami-en2006a-rubric.json) 使用约 58 分 45 秒的[本地 MP4](samples/ami-en2006a.mp4)，画面来自官方会场机位，音轨来自同场混合耳麦录音。录音、画面和人工逐字稿使用 CC BY 4.0。另可用 [Fair Threads 教学例会](evaluation/fair-threads-rubric.json)检查提议与决议、共同负责人及相对截止时间。 [AMI 非情境会议说明](https://groups.inf.ed.ac.uk/ami/corpus/nonscenariomeetings.shtml) · [AMI 下载和授权](https://groups.inf.ed.ac.uk/ami/download/) · [Fair Threads 参考纪要](https://storage.ghost.io/c/40/45/40450136-5dbe-4748-876b-85962ca48e92/content/files/2025/08/CitW-D08-02-Solution-Meeting-Minutes.pdf)

AMI 的历史基线使用同场 MP3 音轨，总耗时 **270.67 秒**，其中转写 **200.31 秒**、生成纪要 **70.19 秒**。生成了 970 个片段和 4 个发言人标签。口径复核 **3/6**，有 1 个阻断项。纪要遗漏嵌套标注的缘由及 Seyfert 星系的标注结论。ISM 的引用片段只提到「它是弥散的」，缺少指明「它」是谁的前文。逐项记录见 `output/evaluation/ami-en2006a-review.json`。

## 新增流程验收

1. 点击纪要或回答中的时间戳后，当前视图保留，出处侧栏显示原文和定位后的播放器。点「查看完整原文」进入并高亮对应片段。
2. 有说话人标签时，可在原文编辑区试听代表片段并保存姓名。试听最多播放 12 秒。
3. 两轮会议内问答都显示各自引用。刷新后重新打开同一会议的问答页，能恢复两轮。校对原文后只显示与当前原文版本匹配的对话。
4. 将两场会议归入同名项目后，分别打开问答页。每场会议只加载自己的问答历史、检索自己的原文，引用也落到本场。

## 长会议新版验收

新版固定 31 道问答题。英伟达 20 道和 AMI 6 道用于开发对照。西雅图 5 道及纪要核对表按整场划为留出集，查看其结果前固定候选设置与题目。记录每题的必答事实和时间区间，几组独立证据必须分别命中。标注文件为 [英伟达](evaluation/nvidia-fy2026-q4-long-qa.json)、[AMI](evaluation/ami-en2006a-qa.json)、[西雅图](evaluation/seattle-2025-07-29-qa.json)。[英伟达](evaluation/nvidia-fy2026-q4-rubric.json)、[AMI](evaluation/ami-en2006a-rubric.json)和[西雅图](evaluation/seattle-2025-07-29-rubric.json)的纪要单独计分。

- 比较旧版句级混合检索、分层检索、分层加轻量重排时固定同一份原文。分别记录证据组覆盖率、所有必需证据都命中率、MRR@10、检索延迟和上下文段数。
- 用真实问答入口再次检查。默认使用相邻发言窗口与原句召回融合、问题子项召回、时间位置优先、定向补前文及一次扩搜。显式设置 `MEETING_RERANK=1` 可测试词项重排。
- `--fact-review-only` 让 Qwen 对每题的必答事实、引用支持和无答案处理分别评三遍，部分答对按事实计分。保留原命令的 Ragas 模式和人工抽查用于诊断。
- 同场参考稿只用来诊断问答、引用和纪要的差异。英伟达使用官方文字稿自动对齐现有时间轴，AMI 使用人工逐字稿，西雅图使用官方字幕。时间对齐误差和转写分句会影响证据命中。
- 纪要另做人工核对，分别记录决策、待办、未决事项和引用。对齐事项、负责人和期限，缺项留空。长会议合并完成后再复查末四分钟，把遗漏的决定、待办和未决事项补到结构化纪要中。

```powershell
$env:PYTHONPATH = '.deps'
python evaluation/compare_retrieval.py evaluation/nvidia-fy2026-q4-long-qa.json --output output/evaluation/nvidia-retrieval-next.json
python evaluation/run_product.py --dataset evaluation/nvidia-fy2026-q4-long-qa.json --use-dashscope --fact-review-only --output output/evaluation/nvidia-qa-next.json
python evaluation/compare_retrieval.py evaluation/seattle-2025-07-29-qa.json --transcript output/evaluation/references/seattle-2025-07-29.srt --output output/evaluation/seattle-reference-next.json
```

窄范围对照报告须注明输入是产品转写还是参考稿。更换输入时，使用新的报告文件名。这 31 道单场会议题用于本项目的迭代验收。

### 首轮长会结果

同稿离线检索对照如下。表中的覆盖率是按题平均的必需证据组命中率，三组都只计有答案题。

| 实际 ASR 转写 | 旧版 | 分层 | 分层加重排 |
| --- | ---: | ---: | ---: |
| 英伟达 | 82.4% | 86.3% | 92.2% |
| AMI | 60.0% | 80.0% | 80.0% |
| 西雅图留出集 | 60.0% | 60.0% | 60.0% |

西雅图官方字幕和 ASR 的绝对时间存在偏差。实际转写使用人工对应到相同原句的证据 ID，字幕轨继续使用时间窗。重排提高了部分题目的证据排序，西雅图全证据命中率仍是 60.0%，因此保持实验选项。

默认版实际问答 31/31 均返回回答，分别由独立裁判评分三遍。英伟达证据覆盖率 **89.2%**、全证据命中率 **82.4%**、必答事实覆盖率 **92.2%**。AMI 分别为 **80.0%**、**60.0%**、**50.0%**，西雅图分别为 **66.7%**、**60.0%**、**57.8%**。实际问答使用了弱证据时的第二次检索，表上离线对照衡量首次召回。报告分别为 `nvidia-long-product-default.json`、`ami-asr-product-default.json`、`seattle-holdout-asr-product-default-aligned.json`，均在 `output/evaluation/` 下。

## 单场会议 RAG 对齐评测

按 [参考评测协议](https://github.com/lixiuyin/meeting-agent/blob/main/backend/docs/benchmarking.md#rag-retrieval) 的检索与端到端问答两层执行。三场长会议均为已见过结果的回归样本，其中曾作为留出集的西雅图也纳入回归。标注答案、证据区间与证据组仅进入评分。官方稿和产品转写稿可各跑一遍，用于定位下游质量差异。

| 层级 | 评分口径 |
| --- | --- |
| 检索 | 向量、分层混合、分层混合加重排在同一份转写稿上比较。计算 Recall、MRR、nDCG @5/@10。召回按标注片段 ID 计数，保留按替代证据组计算的覆盖率和全证据命中率。无答案题在问答阶段评分。候选池未实际触发重排时记录跳过。 |
| 问答 | 独立裁判默认评分三遍。指标包括忠实度、回答相关性、上下文精确率、上下文召回率、答案正确性、引用质量。上下文精确率按生成模型实际收到的片段顺序，从裁判标出的相关片段位置计算平均精确率。上下文召回对照标准答案事实。 |
| 引用与范围 | 程序核对上下文和引用属于当前会议，逐条核对引用 ID 与原文。裁判评估引用是否支持结论，以及重要主张有没有引用覆盖，二者等权计入引用质量。无答案题单独记是否正确承认缺证；这类题的上下文精确率、召回率不参与均值。 |

`--reference-protocol` 使用项目内实现的 Ragas 对齐裁判。旧版 Ragas 软件包评分和事实覆盖率报告可继续用于诊断。纪要沿用独立核对表。跨会议、多文件来源召回和转写错误率不纳入本协议。

```powershell
python evaluation/compare_retrieval.py evaluation/nvidia-fy2026-q4-long-qa.json --output output/evaluation/nvidia-retrieval-comparison.json
python evaluation/run_product.py --dataset evaluation/nvidia-fy2026-q4-long-qa.json --reference-protocol --use-dashscope --output output/evaluation/nvidia-answer-aligned.json
```

单场检索先利用问题中的时间位置和相邻转写窗口，再通过 BM25 与向量排名做 RRF 融合。多个子问题分别召回，命中后补相邻原文，证据不足时扩搜一次。原子问题探测要求 BM25 和向量前列一致才缩小首轮候选，默认关闭，可用 `MEETING_ATOMIC_PROBE=1` 做实验。现有轻量重排可用 `MEETING_RERANK=1`，只在候选池能改变最终入选结果时运行，默认关闭。

首轮固定转写稿检索对照覆盖 27 道有答案题。启用原子探测后，AMI 上下文证据组覆盖率由 80% 降至 60%。轻量重排令英伟达的 nDCG@10 从 0.520 升至 0.587，西雅图从 0.226 升至 0.316，AMI 从 0.198 降至 0.175。当前默认采用分层混合。此次对照衡量首轮检索，完整问答还可能触发扩搜。

参考稿的 31 道问答也全部返回并完成同样的三轮评分。英伟达必答事实覆盖率 **89.2%**，AMI **76.7%**，西雅图 **60.0%**。对应报告为 `nvidia-reference-product-default.json`、`ami-reference-product-default.json` 和 `seattle-holdout-reference-product-default.json`。

新版 AMI 纪要 **4/6，零阻断项**。ISM 引用现在指到明确写明主体的原句。仍漏嵌套标注的缘由和 Seyfert 星系的结论，后者在 ASR 中被写成了 “sea foot galaxies”。西雅图 **4/6，有 1 个阻断项**。表决与税收条件分辨正确，但遗漏五年协议的授权对象和另一方，也漏了两项暂定委员会日期。英伟达 **3/5，有引用阻断项**。会议结束的活动日期保留不完整，另外发现 Q1 营收指引把 `$78 billion` 错写成 78 亿美元。纪要复核见 `ami-asr-notes-v3.json`、`seattle-holdout-asr-notes-v3.json` 和 `nvidia-asr-notes-v3.json`。
