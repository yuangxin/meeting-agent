# Meeting Agent 评测

## 样本与评分范围

使用三场长会议的产品转写稿，共 31 道单场会议问答。27 道有答案，4 道检验能否正确说明信息未披露。每道题的参考答案、必答事实和证据标签只用于评分。实际检索只读取当前会议。

| 样本 | 问答题数 | 问答题集 | 纪要核对表 |
| --- | ---: | --- | --- |
| 英伟达 FY2026 Q4 业绩电话会 | 20 | [题集](evaluation/nvidia-fy2026-q4-long-qa.json) | [核对表](evaluation/nvidia-fy2026-q4-rubric.json) |
| AMI EN2006a 多人会议 | 6 | [题集](evaluation/ami-en2006a-qa.json) | [核对表](evaluation/ami-en2006a-rubric.json) |
| 西雅图市议会 2025-07-29 会议 | 5 | [题集](evaluation/seattle-2025-07-29-qa.json) | [核对表](evaluation/seattle-2025-07-29-rubric.json) |

评测记录问答、引用和纪要质量。媒体录制文件和本地转写记录需自行准备。 [英伟达官方回放](https://investor.nvidia.com/events-and-presentations/events-and-presentations/event-details/2026/NVIDIA-4th-Quarter-FY26-Financial-Results-2026-sO6kGS3C2P/default.aspx) · [AMI 下载与授权](https://groups.inf.ed.ac.uk/ami/download/) · [西雅图市议会会议档案](https://seattle.legistar.com/MeetingDetail.aspx?GUID=BDEFCAF7-EB48-4EF4-91A2-C46A315E0011&ID=1328655)

## 问答实测

31 道题全部收到回答。独立裁判 Qwen 对每道题评分三遍，先按题平均，再汇总到整套题。分数用于说明这三场会议上的实测表现。

| 指标 | 结果 | 题数 |
| --- | ---: | ---: |
| 答案正确性 | 86.0% | 31 |
| 回答相关性 | 93.9% | 31 |
| 忠实度 | 95.1% | 31 |
| 引用质量 | 87.9% | 31 |
| 必答事实覆盖率 | 84.0% | 27 |
| 上下文精确率 | 17.1% | 27 |
| 上下文召回率 | 90.1% | 27 |
| 上下文证据组覆盖率 | 87.0% | 27 |
| 全部必需证据命中率 | 81.5% | 27 |
| Recall@10 | 56.9% | 27 |
| MRR@10 | 0.4195 | 27 |
| nDCG@10 | 0.4031 | 27 |
| 无答案题处理正确率 | 100% | 4 |

## 评测方法

- **检索** 在最终排序上按标注片段 ID 计算 Recall、MRR、nDCG。上下文证据组覆盖率衡量送入生成模型的片段命中了多少组必需证据。每组命中任一等价片段即算命中，全部组命中才计入全证据命中率。
- **问答** 通过产品接口生成实际回答。裁判评估回答的忠实度、相关性、正确性，以及上下文对问题和参考事实的覆盖。上下文精确率按生成模型接收的片段顺序，从相关片段位置计算平均精确率。
- **引用** 程序检查引用的会议、片段 ID 和转写内容。裁判分别评估引用支持与引用完整性，两项等权汇总。无答案题单独记录系统是否正确说明信息未披露。
- **纪要** 使用独立核对表核验决策、待办及未决事项。待办按事项、负责人、期限核对，缺失字段留空。虚构负责人或日期、把提议记为决策、关键引用与结论不符，均记为阻断项。

问答采用项目内实现的 Ragas 对齐评分协议。 [评测协议参考](https://github.com/lixiuyin/meeting-agent/blob/main/backend/docs/benchmarking.md#rag-answer)

## 复现评测

完成 README 的本地安装后，在同一 Python 环境安装评测依赖。通过应用转写测试媒体，并从本地 `/api/history` 查询对应记录的 `id`。以下命令示例使用英伟达题集，使用百炼的独立 Qwen 裁判评分。

```powershell
.\.venv\Scripts\python.exe -m pip install "ragas==0.4.3" openai instructor
$recordId = Read-Host "会议记录 ID"
.\.venv\Scripts\python.exe evaluation/run_product.py --dataset evaluation/nvidia-fy2026-q4-long-qa.json --record-id $recordId --reference-protocol --use-dashscope --output output/evaluation/nvidia-answer.json
.\.venv\Scripts\python.exe evaluation/run_meeting.py --record-id $recordId --rubric evaluation/nvidia-fy2026-q4-rubric.json --output output/evaluation/nvidia-notes.json
```

问答报告保留逐题回答、排序片段 ID、实际上下文 ID、引用、评分和耗时。纪要报告的 `checks` 用于填写 `pass` 或 `fail` 并记录支持判断的时间戳。

## 功能验收

```powershell
.\.venv\Scripts\python.exe -m unittest test_text_ai test_demo test_transcribe
```

1. 上传 MP4 或 MP3，完成转写后可以播放音视频。点击纪要或回答的引用，可定位原文和播放时间。
2. 保存的会议在重启服务后仍可打开。转写和纪要各自支持失败后重试。
3. 编辑并保存纪要，可复制或导出 Markdown。可搜索和校对转写，含发言人标签的记录可编辑姓名。
4. 问答只使用当前会议的内容，并可重新打开历史对话。
5. 历史列表支持改名和删除。确认删除后，从历史记录中移除该会议及项目内保存的音视频副本、转写和纪要。
