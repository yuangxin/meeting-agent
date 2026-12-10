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

使用英伟达业绩电话会、AMI 项目讨论和西雅图市议会三场长会议，共 45 道单场问答题。39 道有答案题用于检索、问答和引用评分，另有 6 道未披露题。纪要按每场独立的要点清单和完整转写核验。

|指标|英伟达|AMI|Seattle|总体|
|---|---:|---:|---:|---:|
|Recall@10|66.7%|42.9%|46.3%|52.0%|
|MRR@10|0.4170|0.4254|0.2240|0.3555|
|Answer Correctness (RAGAS factual F1)|待测 (0/13)|待测 (0/13)|待测 (0/13)|待测 (0/39)|
|Faithfulness|待测 (1/13)|待测 (0/13)|待测 (0/13)|待测 (1/39)|
|Citation Accuracy|待测 (1/13)|待测 (0/13)|待测 (0/13)|待测 (1/39)|
|Key Point Recall|待测 (0/1)|待测 (0/1)|待测 (0/1)|待测 (0/3)|
|Factual Accuracy|待测 (0/1)|待测 (0/1)|待测 (0/1)|待测 (0/3)|
|附项 · 正确拒答|待测 (0/2)|待测 (0/2)|待测 (0/2)|待测 (0/6)|

问答使用 RAGAS 事实 F1 和忠实度，引用与纪要由独立 Qwen 核验。语义评分每项重复三次。括号表示已完成数量。数据来自开发集，尚未经过独立人工全量复核。

详见[题集、评分公式与复现命令](EVALUATION.md)。

运行本地测试。

```powershell
.\.venv\Scripts\python.exe -m unittest test_text_ai test_demo test_transcribe
```

检索与问答评测的组织方式参考 [lixiuyin/meeting-agent](https://github.com/lixiuyin/meeting-agent)。
