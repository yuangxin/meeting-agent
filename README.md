# Meeting Agent

**把会议录音或录像变成可核对的纪要。**

拖入文件后，Meeting Agent 自动转写并生成会议概览、决策、待办和未决问题。点击引用即可定位到原文和播放时间，也可以继续追问本场会议。

## 界面演示

[打开在线交互演示](https://yuangxin.github.io/meeting-agent/) · 通过英伟达 FY2026 Q4 业绩电话会，体验中文纪要、可搜索的会议时间轴和带时间戳引用的预置问答。

以下截图使用英伟达 FY2026 Q4 公开业绩电话会。可以从纪要打开时间戳，也可以在问答页查看回答引用的原句。

![纪要工作台，展示会议摘要、决策、时间戳和章节目录](docs/images/meeting-notes.png)

<details>
<summary>查看原文和问答界面</summary>

![原文页面，展示逐句转写、时间戳、搜索和校对入口](docs/images/meeting-transcript.png)

![问答页面，展示回答、时间戳引用和原文出处侧栏](docs/images/meeting-qa.png)

</details>

## 功能

| 使用场景 | 功能 |
| --- | --- |
| 整理会议 | 拖拽上传 MP3、M4A、WAV 或 MP4 等格式。会议与访谈可选不同纪要模板。 |
| 核对纪要 | 查看决策、待办、负责人和期限。用时间戳回放对应原文，支持原文校对与发言人名称编辑。 |
| 会后追问 | 询问当前会议的事实、决定或细节，查看带时间戳的引用与本场对话历史。 |
| 留存内容 | 按项目整理会议记录，从历史列表删除记录，导出 Markdown 纪要和 TXT 原文。 |

## 工作流

上传会议录音或录像 → FFmpeg 提取音轨 → 百炼 Fun-ASR 转写 → 带时间戳的原文

| 工作台 | 处理方式 |
| --- | --- |
| 纪要 | DeepSeek 分段提炼，再合并为摘要、决策、待办和未决问题。 |
| 原文 | 按时间戳浏览、搜索和校对转写稿。 |
| 问答 | 用 BM25 和向量检索找出相关片段，由 DeepSeek 回答并提供时间戳引用。 |

后端使用 Python、FastAPI 和 Uvicorn，前端使用原生 HTML、CSS 与 JavaScript。文件和会议记录保存在本机。转写会将音轨发送给阿里云百炼，生成纪要和回答时会将相关文本发送给 DeepSeek。

## 本地运行

以 Python 3.11 和 PowerShell 为例。在项目目录运行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

在 `.env` 中配置本机密钥。

| 变量 | 用途 |
| --- | --- |
| `DASHSCOPE_API_KEY` | 北京地域百炼 API Key，工作空间需有 `fun-asr` 调用授权 |
| `DASHSCOPE_WORKSPACE_ID` | 百炼工作空间 ID |
| `DEEPSEEK_API_KEY` | 会议纪要和问答 |

首次使用混合检索时下载本地向量模型。两个模型分别用于英文和中文原文，未缓存时应用会使用 BM25。

```powershell
.\.venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('sentence-transformers/all-MiniLM-L6-v2'); snapshot_download('BAAI/bge-small-zh')"
.\.venv\Scripts\python.exe -m uvicorn demo:app --host 127.0.0.1 --port 8770
```

打开 [本地工作台](http://127.0.0.1:8770/)，上传一段录音或录像。应用面向本机单用户使用，会议数据保存在 `output/history/`。

## 部署完整应用

仓库根目录的 `Dockerfile` 可用于支持 Docker 的云服务。通过服务商的密钥设置注入上面三个 API 变量和至少 16 位的 `MEETING_ACCESS_PASSWORD`。容器默认启动云端访问保护，浏览器里的用户名为 `meeting`。云端入口应使用 HTTPS。

部署平台可用 `/healthz` 检查状态。应用使用单实例和单 worker，并将会议写入 `/app/data/history`。需要保留会议时，将持久卷挂载到 `/app/data`，并给容器用户 UID 1000 写入权限。

## 项目评测方案

评测使用三场约一小时的会议及产品生成的转写稿，覆盖英伟达业绩电话会、AMI 多人讨论和西雅图市议会。共 31 道单场会议题，其中 27 道有答案，4 道检验系统能否说明会议未披露所问信息。每道题预先标注必答事实和证据时间段。例如，英伟达营收指引题需答出金额、浮动范围和对华收入假设。

| 评测环节 | 怎么测 |
| --- | --- |
| 首轮检索 | 固定转写稿，检查前 10 条的 Recall、MRR、nDCG，再检查补齐相邻原文后是否找全每道题所需的证据。 |
| 问答与引用 | 通过产品接口答题。独立 Qwen 裁判按 Ragas 对齐口径逐题评分三遍，检查正确性、相关性、忠实度、上下文精确率和召回率，以及引用是否支撑结论。程序校验引用属于当前会议且能定位到对应原文。 |
| 会议纪要 | 按每场会议的核对表检查决策、待办、负责人、期限和未决事项，逐项查看引用。把提议写成决定或写出无依据的负责人和日期，记为阻断项。 |

### 当前首轮检索结果

以下为当前检索方案在 27 道有答案题上的离线结果。

| 指标 | 实测结果 |
| --- | ---: |
| 上下文证据组覆盖率 | 84.0% |
| 全部必需证据命中率 | 77.8% |
| Recall@10 | 63.0% |
| MRR@10 | 0.4545 |
| nDCG@10 | 0.4315 |

长会议问答使用 BM25 和向量检索查找原文片段，并用 RRF 合并排名。多条件问题可分别检索各子项，选中片段后补相邻原文，证据不足时扩搜一次。评测口径、题集和复现命令见 [EVALUATION.md](EVALUATION.md)。

运行本地测试。

```powershell
.\.venv\Scripts\python.exe -m unittest test_text_ai test_demo test_transcribe
```

检索与问答评测的组织方式参考 [lixiuyin/meeting-agent](https://github.com/lixiuyin/meeting-agent)。
