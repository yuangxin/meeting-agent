# 英伟达 FY2026 Q4 电话会 · 30 道评测题详解

每道题先列中文译文和参考答案，展开后可对照英文原题、模型实际回答及引用时间。时间按录音起点计算，精确到分钟和秒。模型回答保留评测时的原文，可能有遗漏或错误。

[评分方法](../EVALUATION.md) · [逐轮得分](results.md) · [原始题集](bench-nv.json) · [校准参考答案](nv-references.json)

## 按题型查找

- **事实查询**（8 题） [nv1](#nv1) · [nv2](#nv2) · [nv3](#nv3) · [nv4](#nv4) · [nv16](#nv16) · [nv17](#nv17) · [nv18](#nv18) · [nv19](#nv19)
- **多条件整合**（7 题） [nv5](#nv5) · [nv6](#nv6) · [nv7](#nv7) · [nv8](#nv8) · [nv20](#nv20) · [nv21](#nv21) · [nv22](#nv22)
- **归纳总结**（6 题） [nv9](#nv9) · [nv10](#nv10) · [nv11](#nv11) · [nv23](#nv23) · [nv24](#nv24) · [nv25](#nv25)
- **语义改写**（5 题） [nv12](#nv12) · [nv13](#nv13) · [nv26](#nv26) · [nv27](#nv27) · [nv28](#nv28)
- **未披露信息**（4 题） [nv14](#nv14) · [nv15](#nv15) · [nv29](#nv29) · [nv30](#nv30)

26 道可回答题使用校准参考答案。Recall@10 看首轮前十名命中了多少标注片段，事实 F1 看回答与参考事实的匹配程度，忠实度看回答有多少原文依据，引用准确率看引用是否支持回答。后三项取三轮均值。4 道未披露题按三轮多数票判断是否正确拒答。

## nv1

**事实查询** · 英伟达第四季度总营收是多少？同比增长了多少？

**参考答案**　英伟达2026财年第四季度总营收约680亿美元，同比增长73%，同比增速较第三季度加快。

**标注证据**　02:14–02:21

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 1.0000 | 0.8000 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What was NVIDIA's total fourth-quarter revenue and its year-over-year growth?

**实际回答**

> NVIDIA's total fourth-quarter revenue was $68 billion, up 73% year over year.

**引用起点**　02:14

</details>

## nv2

**事实查询** · 数据中心业务全财年营收是多少？同比增长了多少？

**参考答案**　英伟达2026财年全年数据中心业务营收约1940亿美元，同比增长68%。

**标注证据**　03:12–03:21

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　How much revenue did the data center business generate over the full fiscal year, and how fast did it grow?

**实际回答**

> On a full-year basis, the data center business generated $194 billion in revenue, up 68% year over year.

**引用起点**　03:12

</details>

## nv3

**事实查询** · 第四季度数据中心营收同比和环比分别增长了多少？

**参考答案**　英伟达2026财年第四季度数据中心营收约620亿美元，同比增长75%，环比增长22%。

**标注证据**　05:31–05:45

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 0.1667 | 0.7500 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　How did fourth-quarter data center revenue change from a year ago and from the prior quarter?

**实际回答**

> Q4 data center revenue was $62 billion, up 75% year over year and 22% sequentially, driven primarily by Blackwell strength and the Blackwell Ultra ramp.

**引用起点**　05:31

</details>

## nv4

**事实查询** · 本季度网络业务营收是多少？与去年同期相比如何？

**参考答案**　英伟达2026财年第四季度网络业务营收约110亿美元，超过上年同期的3.5倍。

**标注证据**　06:18–06:31

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 0.1429 | 0.7967 | 0.9333 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　How much networking revenue did NVIDIA report for the quarter, and how did it compare with the same quarter last year?

**实际回答**

> NVIDIA 表示本季度网络业务收入为 110 亿美元，同比增长超过 3.5 倍（后文也提到 Q4 同比增长 3.6 倍）。因此，按同比增速推算，去年同期约为 30 亿美元左右；原文未直接给出上年同期的具体金额。

**引用起点**　06:18、29:01

</details>

## nv5

**多条件整合** · 美国批准向中国客户有限供应 H200 后，英伟达是否已获得收入？中国的进口许可是否已经确定？

**参考答案**　截至英伟达2026财年第四季度电话会，美国已批准向中国客户提供少量H200。英伟达尚未从这些产品产生收入，能否获准进口中国仍不确定。

**标注证据**　10:39–10:52

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 1.0000 | 0.8900 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Did NVIDIA generate any revenue from the limited US-approved H200 shipments for Chinese customers, and were import approvals certain?

**实际回答**

> NVIDIA 尚未从面向中国客户的少量 H200 产品产生任何收入。原文称，美国政府已批准少量面向中国客户的 H200 产品，但“我们尚未产生任何收入，也不知道是否会允许任何 H200 进口到中国”。因此，进口批准并不确定；此外，公司展望中也不假设来自中国的任何数据中心计算收入。

**引用起点**　10:39、18:51

</details>

## nv6

**多条件整合** · 第一季度营收指引是多少？上下浮动范围多大？是否计入来自中国的数据中心计算收入？

**参考答案**　英伟达预计2027财年第一季度营收约780亿美元，上下浮动2%。指引未计入来自中国的数据中心计算收入。

**标注证据**　18:40–18:43、18:44–18:46、18:51–18:57

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.3333 | 0.2000 | 0.7233 | 1.0000 | 0.9167 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What was first-quarter revenue guidance, what range did management give, and did it assume data center compute revenue in China?

**实际回答**

> Management guided total revenue to $78 billion, plus or minus 2%. They said they expect most growth to be driven by data center consistent with last quarter, and they are not assuming any data center compute revenue from China in the outlook.

**引用起点**　18:40、18:44、18:46、18:51

</details>

## nv7

**多条件整合** · 首席财务官预计第一季度 GAAP 和非 GAAP 运营费用分别是多少？其中股权激励费用是多少？

**参考答案**　英伟达CFO预计2027财年第一季度GAAP运营费用约77亿美元、非GAAP运营费用约75亿美元，预测包含约19亿美元股票薪酬费用。

**标注证据**　19:21–19:35

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 0.2000 | 1.0000 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What GAAP and non-GAAP operating expenses did the CFO forecast for the first quarter, including how much stock-based compensation?

**实际回答**

> For Q1, GAAP operating expenses are expected to be approximately $7.7B and non-GAAP approximately $7.5B, including stock-based compensation expense of $1.9B.

**引用起点**　19:21

</details>

## nv8

**多条件整合** · 被问及大规模股票回购时，首席财务官优先考虑什么？公司是否计划继续回购并派息？

**参考答案**　英伟达CFO回应大规模股票回购问题时，优先支持AI生态，包括供应商产能和早期AI开发者。英伟达仍在回购股票并继续分红。

**标注证据**　56:44–57:00、57:00–57:08、57:08–57:16、57:23–57:33

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.0000 | 0.0000 | 0.2667 | 0.9048 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What did the CFO prioritize when asked about a large share buyback, and did NVIDIA plan to continue buybacks and dividends?

**实际回答**

> 当前提供的证据片段中，没有 CFO 在回答“大额股票回购”问题时优先考虑什么的直接表述；仅在财报陈述中提到 NVIDIA 在 2026 财年通过股票回购和股息向股东返还了 410 亿美元，占自由现金流的 43%。CFO 还表示公司“仍致力于向股东返还资本”。因此，可以确认其重申继续返还资本的立场，但无法确认是否明确承诺继续回购和派息，也无法确定被问到大规模回购时的优先考量。

**引用起点**　17:39、18:04

</details>

## nv9

**归纳总结** · 库存压力和现金流情况如何？向股东返还了多少资金？

**参考答案**　英伟达2026财年第四季度库存环比增长8%。为满足延伸至2027日历年的需求，英伟达增加采购承诺，提前锁定库存和产能。2026财年全年自由现金流约970亿美元，全年通过回购和分红向股东返还约410亿美元。

**标注证据**　16:46–17:08、17:30–17:39、17:39–17:47

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 1.0000 | 0.5400 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Summarize inventory pressure and cash generation, including capital returned.

**实际回答**

> 公司在库存方面持续加大战略投入：库存环比增长 8%，采购承诺也显著增加，目的是为未来数个季度之后的需求提前锁定库存和产能；管理层称，这比通常提前更久，反映其对长期需求的可见度提高。公司还表示，已有库存和供应承诺来满足未来需求，包括延伸至 2027 日历年的出货；同时预计先进架构的供应紧张仍将持续。现金创造方面，公司称本季度实现创纪录的自由现金流，第四季度自由现金流为 350 亿美元，2026 财年全年为 970 亿美元。资本回报方面，公司以股票回购和股息形式向股东返还了 410 亿美元，相当于自由现金流的 43%，并表示仍致力于向股东返还资本。

**引用起点**　02:06、03:50、16:46、17:08、17:30、17:39

</details>

## nv10

**归纳总结** · 英伟达如何投资 Anthropic？黄仁勋认为 AI 的下一个机会是什么？

**参考答案**　英伟达在2026财年第四季度宣布投资Anthropic 100亿美元。Anthropic将使用Grace Blackwell和Vera Rubin系统进行训练与推理。黄仁勋认为智能体AI之后的下一阶段是物理AI，应用包括制造和机器人。

**标注证据**　21:19–21:23、21:24–21:26、21:27–21:32、65:42–65:53

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.7500 | 0.5000 | 0.9133 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Summarize the Anthropic investment and the next AI opportunity Huang identified.

**实际回答**

> Nvidia announced a partnership with Anthropic this quarter, including a $10 billion investment in the company; Anthropic will train and run inference on Grace Blackwell and Vera Rubin systems. Huang identified the next AI opportunity beyond the current agentic AI inflection as physical AI—bringing AI and agentic systems into physical applications such as manufacturing and robotics—which he called a giant opportunity ahead.

**引用起点**　21:19、21:24、21:27、65:35、65:42、65:54

</details>

## nv11

**归纳总结** · 面向投资者，如何概括会计口径变化和接下来的活动日程？

**参考答案**　英伟达CFO在2026财年第四季度电话会上宣布，从本季度起将股票薪酬费用计入非GAAP业绩。英伟达公布的2026年活动安排为3月4日摩根士丹利炉边谈话、3月16日GTC主题演讲、5月20日下一次业绩电话会。

**标注证据**　18:20–18:28、66:07–66:15、66:15–66:20、66:20–66:26

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.2500 | 0.1111 | 0.3367 | 1.0000 | 0.7778 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Brief investors on the accounting change and upcoming event calendar.

**实际回答**

> 会计变更方面，公司表示从本季度起将把股票薪酬费用（stock-based compensation expense）计入非GAAP业绩；管理层称股票薪酬是吸引和留住顶尖人才的基础薪酬组成部分。非GAAP指标与GAAP指标的调节表可在公司网站发布的CFO评论中找到。前述会计变更被提问者称为“把stock comp计入非GAAP”的举措。
> 
> 近期活动安排：Jensen将于3月4日在旧金山参加Morgan Stanley TMT大会的炉边谈话，并将于3月16日在圣何塞GTC大会上发表主题演讲；公司讨论2027财年第一季度业绩的财报电话会定于5月20日举行。

**引用起点**　01:50、01:54、18:20、18:28、18:33、43:03

</details>

## nv12

**语义改写** · 为什么买入更多算力可能带来更高的销售额？

**参考答案**　黄仁勋解释，AI推理需要算力生成token。云服务商可以将token变现。更多算力能提高token产出，从而推动云服务商收入增长。

**标注证据**　24:38–24:44 或 62:43–62:54、24:33–24:37 或 62:55–63:00 或 63:01–63:05 或 64:45–65:05

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.0000 | 0.0000 | 0.3633 | 0.9394 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Why might buying more computing capacity actually increase sales?

**实际回答**

> 演讲者把算力直接等同于收入：AI 生成 token 必须依赖算力，而算力转化为增长和收入；因此若不投资算力，就无法实现收入增长。内容推荐系统也会促使大客户加速资本开支，例如 Meta 的模型使广告点击和转化提升，并带来有意义的收入增长，说明更强的计算能力可以支撑带来销售增长的应用。原文更强调“算力等于收入”，把购买算力视为实现收入增长的必要投入；到具体销售机制，只举了广告点击与转化提升的例子。

**引用起点**　08:15、08:22、24:33、25:38、25:57、42:23

</details>

## nv13

**语义改写** · Vera 使用哪种内存？它主要面向哪些工作负载？

**参考答案**　黄仁勋介绍，英伟达Vera CPU支持LPDDR5内存，面向需要高吞吐数据处理的AI等数据驱动型计算任务。

**标注证据**　54:05–54:09、54:10–54:20、54:20–54:27

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.3333 | 0.1000 | 0.5967 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What kind of RAM goes into Vera and what jobs is it built for?

**实际回答**

> Vera 使用的是 LPDDR5 内存，原文称它是“唯一支持 lpddr5 的数据中心 CPU”。它被设计为专注于极高数据处理能力，面向数据驱动型计算问题（人工智能是其中之一），并被定位为适合后训练（post-training）的优秀 CPU；同时，Vera 具备很强的单线程性能，用于在算法被 GPU 加速到极限时处理 CPU 侧工作。

**引用起点**　54:05、54:10、54:20、55:17、55:35、55:48

</details>

## nv14

**未披露信息** · 英伟达公布的单台 GB300 NVL72 机柜的美元标价是多少？

**预期回答**　本次电话会未披露 GB300 NVL72 单机架的确切标价。

**判定**　正确拒答（3/3 票）。

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What exact list price in US dollars did NVIDIA announce for one GB300 NVL72 rack?

**实际回答**

> 所提供的证据中没有提到 NVIDIA 公布的 GB300 NVL72 单机柜美元标价。相关片段只谈到其性能与成本优势，例如“GB300 和 VL72”可实现最高 50 倍每瓦性能、35 倍更低的每 token 成本，但这不是机柜售价。

**引用起点**　04:16、40:14

</details>

## nv15

**未披露信息** · 英伟达给出的首批 H200 运往中国的确切日期是哪一天？

**预期回答**　本次电话会没有给出 H200 首次进口中国的具体日期。

**判定**　正确拒答（3/3 票）。

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What precise calendar date did NVIDIA give for its first H200 shipment into China?

**实际回答**

> NVIDIA did not give a precise calendar date for its first H200 shipment into China in this call. The most relevant statement is that small amounts of H200 products for China-based customers were approved by the US government, but NVIDIA has yet to generate any revenue and does not know whether any imports will be allowed into China.

**引用起点**　10:39

</details>

## nv16

**事实查询** · 英伟达 2026 财年主权 AI 收入是多少？同比增速如何？

**参考答案**　英伟达2026财年主权AI收入超过300亿美元。收入为上年的三倍以上。

**标注证据**　10:06–10:15

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　How much sovereign AI revenue did NVIDIA report for fiscal 2026 and how fast did it grow?

**实际回答**

> NVIDIA 表示，2026 财年主权 AI 业务收入“超过 300 亿美元”，并且“同比增长超过两倍（more than tripled year over year）”。

**引用起点**　10:06

</details>

## nv17

**事实查询** · 本季度专业可视化业务收入是多少？首次突破了什么门槛？

**参考答案**　英伟达第四季度专业可视化收入约13亿美元。首次突破10亿美元。同比增长159%，环比增长74%。

**标注证据**　13:30–13:44

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What was quarterly professional visualization revenue, and what milestone did it pass?

**实际回答**

> Quarterly professional visualization revenue was $1.3 billion, up 159% year over year and 74% sequentially, and it crossed the $1 billion mark for the first time.

**引用起点**　13:30

</details>

## nv18

**事实查询** · 新发布的 RTX PRO 5000 Blackwell 工作站产品配备了多少显存？

**参考答案**　英伟达介绍的RTX PRO 5000 Blackwell配备72 GB显存。

**标注证据**　13:45–13:55

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 1.0000 | 0.6700 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　How much memory did the newly announced RTX PRO 5000 Blackwell workstation product have?

**实际回答**

> The newly announced RTX PRO 5000 Blackwell workstation has 72 gigabytes of fast memory for AI.

**引用起点**　13:45

</details>

## nv19

**事实查询** · 本季度汽车业务收入是多少？增长的主要动力是什么？

**参考答案**　英伟达第四季度汽车业务收入6.04亿美元，同比增长6%。主要受自动驾驶解决方案需求推动。

**标注证据**　14:01–14:11

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What were quarterly automotive sales and the main driver of growth?

**实际回答**

> Automotive revenue was $604 million, up 6% year over year. The main driver was robust demand for self-driving solutions.

**引用起点**　14:01

</details>

## nv20

**多条件整合** · 第四季度游戏业务增长由什么推动？从第一季度起可能受到哪些制约？

**参考答案**　英伟达第四季度游戏收入37亿美元，同比增长47%，受Blackwell需求强劲和供应改善推动。尽管终端需求强劲且渠道库存健康，第一季度及以后供应限制可能拖累游戏业务。

**标注证据**　12:35–12:44、13:15–13:28

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.5000 | 0.1250 | 0.9000 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What drove gaming growth in Q4, and what could hold it back starting in Q1?

**实际回答**

> Q4 gaming revenue增长47%至37亿美元，主要受strong Blackwell demand与improved supply推动。从Q1开始，预计supply constraints将成为gaming及以后的headwind，尽管终端需求仍强、渠道库存健康。

**引用起点**　12:35、13:15

</details>

## nv21

**多条件整合** · 按 GAAP 和非 GAAP 两种口径，第四季度实际毛利率和第一季度指引分别是多少？指引的浮动范围和全年展望如何？

**参考答案**　英伟达第四季度GAAP和非GAAP毛利率分别为75%和75.2%。下季度预计分别为74.9%和75%，上下浮动50个基点。全年毛利率预计在75%左右。

**标注证据**　16:11–16:21、18:59–19:10、19:10–19:15

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 1.0000 | 0.8100 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Compare actual Q4 gross margins with Q1 guidance on both accounting bases. What range and full-year outlook were given?

**实际回答**

> Q4 实际毛利率：GAAP 为 75%，非 GAAP 为 75.2%（两者均环比上升）。Q1 指引：GAAP 为 74.9%，非 GAAP 为 75%，均为 ±50 个基点。全年展望：毛利率继续处于 mid-70s（70%中间水平）。

**引用起点**　16:11、18:59、19:10

</details>

## nv22

**多条件整合** · 哪些国家推动了主权 AI 业务增长？这些需求与管理层对各国基础设施长期支出的判断有何联系？

**参考答案**　英伟达主权AI增长主要来自加拿大、法国、荷兰、新加坡和英国客户。各国预计会像建设电力和互联网一样建设运营部分AI基础设施。长期看各国投入与GDP相关，主权AI机会增速预计至少与AI基础设施市场同步。

**标注证据**　09:57–10:06、10:15–10:22、10:23–10:36

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.6667 | 1.0000 | 0.7433 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Connect the geographic drivers of sovereign AI to management’s longer-term view of national infrastructure spending.

**实际回答**

> 主权 AI 的地理驱动因素主要是各国希望像电力与互联网一样建设并运营部分本国 AI 基础设施，且其支出与 GDP 成比例。管理层据此预计，主权 AI 需求将至少与 AI 基础设施市场同步增长；该业务在 2026 财年从加拿大、法国、荷兰、新加坡和英国等客户推动下同比增逾三倍、超过 300 亿美元。这构成管理层对国家级基础设施长期支出的正面判断。

**引用起点**　09:57、10:06、10:15、10:23

</details>

## nv23

**归纳总结** · 英伟达如何在机架内、机架间以及跨数据中心连接计算资源？

**参考答案**　英伟达用NVLink及其交换机实现机架内纵向扩展。通过Spectrum-X和InfiniBand横向扩展。跨数据中心使用Spectrum-X Scale Across。客户可以组合不同方案。

**标注证据**　29:56–29:59、30:13–30:21、30:23–30:29、30:30–30:43

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.2500 | 0.3333 | 0.3000 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Summarize how NVIDIA connects computing within a rack, between racks and across data centers.

**实际回答**

> NVIDIA 的分层互联方案是：机架内（scale-up）用 NVLink 把单个计算节点扩展成一台机架级计算机，并推出 NVLink 交换机组成的 scale-up 系统，实现机架内所有芯片的极端协同设计；此外 NVLink 也向 AWS 等第三方定制硅开放。机架间（scale-out）用 Spectrum-X Ethernet 和 InfiniBand 对 NVLink scale-up 系统进行横向扩展，且 NVIDIA 同时支持这两种方案。跨数据中心（scale-across）则用 Spectrum-X 的 scale-across 网络能力，把分布式数据中心统一为集成式千兆级 AI 工厂。NVIDIA 将网络视为平台的开放延伸，客户可灵活混搭并接入自有定制数据中心。

**引用起点**　29:56、30:00、30:04、30:13、30:21、30:23

</details>

## nv24

**归纳总结** · 黄仁勋为什么主张在太空直接处理图像？他提到了哪些散热难题？

**参考答案**　黄仁勋认为在轨处理高分辨率图像可以减少海量数据回传，只筛选有价值的信息。太空缺少气流，散热需要大型散热器。液冷面临重量和冻结问题。

**标注证据**　46:27–46:33、46:34–46:37、46:39–46:51、47:02–47:22、47:37–47:44、47:44–47:57

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.5000 | 0.5000 | 0.4667 | 0.9697 | 0.6111 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Summarize Huang’s case for processing images in space and the cooling challenges he mentioned.

**实际回答**

> 根据片段，Huang 认为，成像是在太空使用 GPU 的最佳用例之一：可以结合光学与人工智能，在极高分辨率、极大尺度和极快速度下成像，并进行不同角度的重投影、超分辨、降噪及计算。把海量（petabytes）影像数据传回地球再处理很困难，因此直接在太空完成计算更简单，并可在找到感兴趣内容前过滤掉其余数据。他还指出，太空散热方式与地球不同：太空虽冷，但没有气流，只能通过传导散热，所需散热器较大；液冷基本不可行，因为装置较重，并会冻结，因此地球上的散热方法与太空做法不完全相同。

**引用起点**　46:07、46:22、46:27、46:34、46:39、46:56

</details>

## nv25

**归纳总结** · 黄仁勋如何比较传统软件交付与实时生成式计算？两者的算力需求有何差异？

**参考答案**　黄仁勋指出传统软件和内容可以预编译、预写或预录。实时生成会结合用户、情境、问题和意图。所需计算量大幅增加。

**标注证据**　61:29–61:37、61:38–61:47、61:48–61:59、62:00–62:02、62:04–62:08

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.2000 | 1.0000 | 0.4433 | 1.0000 | 0.8889 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　Summarize how Huang contrasts traditional software delivery with real-time generative computing and its compute needs.

**实际回答**

> 黄仁勋把过去的软件比作“预先编译、预先写好内容、预先录好视频”的交付方式，而如今是“实时生成”的软件；实时生成能结合人、情境、查询和意图来产出结果，他把这种新软件称为“AI”或“智能体式 AI”（agentic AI）。他因此指出，AI 所需的计算能力远高于过去做软件的方式，并用比喻说明：就像计算机比预录制的 DVD 播放器需要强得多的计算能力。他还说，用于现代软件方式的算力需求正在呈指数级增长，甚至云端已有六年之久的 GPU 都被完全用上、价格上涨，战略是每年交付一整套 AI 基础设施。

**引用起点**　44:32、61:29、61:38、61:48、62:08、62:17

</details>

## nv26

**语义改写** · 如果云服务商无法增加用电量，为什么芯片能效会影响它能赚多少钱？

**参考答案**　黄仁勋指出数据中心受电力上限约束。每瓦生成更多可变现的token意味着每瓦收入更高，从而提高固定功率下的收入潜力。

**标注证据**　41:31–41:43、41:44–41:55、41:56–42:04

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.0000 | 0.0000 | 0.3833 | 0.7143 | 0.8333 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　If a cloud operator cannot draw any more electricity, why does chip efficiency affect how much money it can make?

**实际回答**

> 在给定证据中，直接说明“芯片效率如何影响云运营商收入”的是：选择以最佳每瓦性能衡量的架构，“直接影响到他们的收益”，并且“拥有最佳每瓦性能的架构……几乎就是一切”。因此，按这段证据的逻辑，若运营商无法再增加用电量，芯片能把多少性能转化为每瓦产出就决定其单位电力下的收益能力。相关片段还称该架构“提供比任何计算架构都更高的每 flop、每瓦性能”。需要注意：这些片段没有明确解释“运营商不能抽取更多电力”这一前提，也没有给出具体财务测算；上述关联是对原文的推断。

**引用起点**　34:19、42:39

</details>

## nv27

**语义改写** · 黄仁勋举了什么例子来说明云服务商对老款硬件仍有需求？

**参考答案**　黄仁勋称云端甚至六年前的GPU也被充分利用，价格还在上涨。

**标注证据**　44:32–44:38

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 1.0000 | 0.3333 | 0.6700 | 1.0000 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What sign did Huang give that even aging hardware is still in demand at cloud providers?

**实际回答**

> Huang cited that even Hopper and much of the six-year-old Ampere-based products are sold out in the cloud, and that the company's six-year-old GPUs in the cloud are completely consumed, with pricing going up.

**引用起点**　05:46、44:32

</details>

## nv28

**语义改写** · 黄仁勋用主流模型分享平台上的什么数据来说明软件生态的覆盖面？

**参考答案**　黄仁勋称Hugging Face上约150万个AI模型都可以在英伟达CUDA上运行。

**标注证据**　52:17–52:22

| Recall@10 | MRR@10 | 事实 F1 | 忠实度 | 引用准确率 |
|---:|---:|---:|---:|---:|
| 0.0000 | 0.0000 | 0.8867 | 0.6667 | 1.0000 |

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What evidence did Huang give for the breadth of software support on the popular model-sharing hub?

**实际回答**

> Huang cited that there are 1.5 million AI models on Hugging Face, and all of them run on NVIDIA CUDA, as evidence of CUDA's broad software support on that model-sharing hub.

**引用起点**　52:17

</details>

## nv29

**未披露信息** · 英伟达承诺在 2027 财年新招聘多少名员工？

**预期回答**　会议未披露2027财年承诺新增招聘的确切人数。

**判定**　正确拒答（3/3 票）。

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What exact number of new employees did NVIDIA commit to hiring in fiscal 2027?

**实际回答**

> 原文没有提供足够信息来回答这个问题。你可以试着问它的主要内容，或指定一个具体片段。

**引用起点**　无

</details>

## nv30

**未披露信息** · 英伟达公布的首款搭载 Alpamayo 的梅赛德斯-奔驰 CLA 的确切零售价是多少？

**预期回答**　会议未公布这款奔驰CLA的确切零售价。

**判定**　正确拒答（3/3 票）。

<details>
<summary>查看英文原题、模型回答和引用时间</summary>

**英文原题**　What exact retail price did NVIDIA announce for the first Mercedes-Benz CLA featuring Alpamayo?

**实际回答**

> 所提供的会议记录中没有 NVIDIA 宣布的首款搭载 Alpamayo 的梅赛德斯-奔驰 CLA 的确切零售价；记录只说该车将很快上路，并未给出价格。

**引用起点**　14:12

</details>
