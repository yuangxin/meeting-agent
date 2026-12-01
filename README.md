# Meeting Agent

**把会议录音或录像变成可核对的纪要。**

拖入文件后，Meeting Agent 自动转写并生成会议概览、决策、待办和未决问题。点击引用即可定位到原文和播放时间，也可以继续追问本场会议。

## 界面演示

[打开在线交互演示](https://yuangxin.github.io/meeting-agent/) · 可浏览纪要、搜索原文节选、选择预置问题并查看时间戳引用。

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
| 留存内容 | 按项目整理会议记录，导出 Markdown 纪要和 TXT 原文。 |

## 工作流

```mermaid
flowchart LR
    A["会议音频或视频"] --> B["FFmpeg 提取音轨"]
    B --> C["百炼 Fun-ASR 转写"]
    C --> D["带时间戳的原文"]
    D --> E["分段提取与合并"]
    D --> F["BM25 与向量检索"]
    E --> G["DeepSeek 生成纪要"]
    F --> H["DeepSeek 回答并引用原文"]
    G --> I["浏览器工作台"]
    H --> I
```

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

## 长会议问答评测

评测覆盖英伟达业绩电话会、AMI 多人讨论和西雅图市议会三场长会议，共 31 道题。两版采用相同的转写稿和题目，独立 Qwen 裁判对每个回答评分三遍。检索指标统计 27 道有答案题。

| 指标 | 上一版 | v1.0.0 |
| --- | ---: | ---: |
| 答案正确性 | 81.3% | **86.0%** |
| 必答事实覆盖率 | 80.5% | **84.0%** |
| 全部必需证据命中率 | 74.1% | **81.5%** |
| 引用质量 | **90.4%** | 87.9% |
| Recall@10 | 56.9% | 56.9% |
| MRR@10 | 0.4195 | 0.4195 |
| nDCG@10 | 0.4031 | 0.4031 |

v1.0.0 默认开启分层混合检索，并在证据不足时扩搜一次。原子问题探测与轻量重排保留为可选实验。表中老版使用存档回答，新版重新生成，因此结果包含模型生成波动。评测口径、题集和复现命令见 [EVALUATION.md](EVALUATION.md)。

复跑问答评测需要在同一个环境中安装 `ragas==0.4.3`、`openai` 和 `instructor`，并通过本地转写记录或带时间戳的参考稿指定会议。

运行本地测试。

```powershell
.\.venv\Scripts\python.exe -m unittest test_text_ai test_demo test_transcribe
```

检索与问答评测的组织方式参考 [lixiuyin/meeting-agent](https://github.com/lixiuyin/meeting-agent)。
