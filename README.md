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
| 问答 | LangChain 并行执行 BM25 和本地向量检索，按排名融合结果并补充相邻原文，由 DeepSeek 回答并提供时间戳引用。 |

后端使用 Python、FastAPI 和 Uvicorn，前端使用原生 HTML、CSS 与 JavaScript。文件和会议记录保存在本机。转写会将音轨发送给阿里云百炼，生成纪要和回答时会将相关文本发送给 DeepSeek。

### LangChain 长会议问答流程

当转写达到 40 个片段时，系统对具体问题启用长会议检索。每个片段封装为 LangChain `Document`，保留原文、片段 ID 和时间戳，方便从答案跳回录音。

```mermaid
flowchart TD
    A["用户提问"] --> B["结合对话补全追问，按需转换查询语言"]
    B --> C["LangChain RunnableParallel"]
    C --> D["BM25Plus 关键词检索"]
    C --> E["本地向量语义检索"]
    D --> F["RRF 融合排名"]
    E --> F
    F --> G["合并子问题结果，优先选取指定时段"]
    G --> H["补充相邻原文，按时间排序"]
    H --> I["DeepSeek 根据证据回答"]
    I --> J{"证据不足且可补查？"}
    J -->|是| K["扩搜或回读短全文，最多一次"]
    K --> L["合并证据并重新回答"]
    L --> M["校验引用片段 ID"]
    J -->|否| M
    M --> N["展示答案和时间戳，标明无法确认的内容"]
```

默认首轮选取 10 个候选片段，扩搜时增至 16 个。补充相邻原文后，实际送给模型的片段可能更多。向量模型不可用时，系统使用 BM25Plus 检索。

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

## 长会议评测

评测使用约 67 分钟的英伟达 FY2026 Q4 业绩电话会，共 30 道题。26 道可回答题用于检索、问答和引用评分，4 道未披露题用于检验系统能否正确拒答。每道题固定一份回答，由独立的 Qwen 裁判进行三轮语义评分。

| 评测维度 | 指标 | 结果 |
| --- | --- | ---: |
| 首轮检索 | Recall@10（证据召回率） | 64.6% |
| 首轮排序 | MRR@10（平均倒数排名） | 0.5274 |
| 最终上下文 | Context Coverage（证据组覆盖率） | 88.8% |
| 问答 | 事实 F1（校准） | 70.2% |
| 问答 | Faithfulness（回答忠实度） | 96.6% |
| 引用 | Citation Accuracy（引用准确率） | 96.3% |
| 拒答 | 未披露题正确拒答 | 4/4 |
| 纪要 | 关键要点召回率 | 100.0% |
| 纪要 | 事实准确率 | 100.0% |

事实 F1 使用 RAGAS FactualCorrectness 衡量回答与参考答案的事实匹配程度。纪要单独核验，三轮均覆盖 4 个预设要点，每轮抽取的 9 项事实均有原文支持。以上结果来自单场会议。

[30 道评测题详解](evaluation/questions.md) · [评测方法与复现](EVALUATION.md) · [逐题和逐轮得分](evaluation/results.md) · [原始题集](evaluation/bench-nv.json) · [F1 参考答案](evaluation/nv-references.json)

## 自动化测试

在配置好依赖的项目环境中运行。

```powershell
python -m unittest test_text_ai test_demo test_transcribe
python -m unittest discover -s evaluation -p test_benchmark.py
```

评测和检索设计参考 [lixiuyin/meeting-agent](https://github.com/lixiuyin/meeting-agent)。
