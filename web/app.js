"use strict";

const element = (id) => document.getElementById(id);
const drop = element("drop");
const input = element("file");
const start = element("start");
const videoPlayer = element("player");
const audioPlayer = element("audio-player");
const status = element("status");
const progress = element("progress");
const progressBox = element("progress-box");
const speakerOptions = element("speaker-options");
const speakerCount = element("speaker-count");
const template = element("template");
const segments = element("segments");
const download = element("download");
const maxBytes = 512 * 1024 * 1024;
const audioName = /\.(mp3|m4a|wav)$/i;
const mediaName = /\.(mp3|m4a|wav|mp4|mov|webm|mkv|m4v|avi)$/i;
const stateLabels = {
  extracting: "正在准备转写音频…",
  uploading: "正在上传音轨到百炼…",
  transcribing: "百炼正在转写，较长的录音或录像可能需要几分钟…",
};

let selectedFile;
let activeId;
let activeJob;
let viewVersion = 0;
let player;
let previewUrl;
let completedResult;
let completedAnalysis;
let sourceEditing = false;
let sourceEditor;
let busy = false;
const deletingRecords = new Set();
let notesRevision = 0;
let speakerNames = {};
let searchMatches = [];
let searchIndex = 0;
let documentId;
let analysisPending = false;
let questionPending = false;
let questionLoad = 0;
let historyRecords = [];
let currentEvidence;
let evidenceTrigger;
let speakerPreview;

function message(text, error = false) {
  status.textContent = text;
  status.classList.toggle("error", error);
  status.hidden = !text;
}

function updateControls() {
  input.disabled = busy;
  element("new-meeting").disabled = busy;
  speakerCount.disabled = busy;
  template.disabled = busy;
  start.disabled = busy || !selectedFile;
  drop.setAttribute("aria-disabled", String(busy));
}

function showFile(files) {
  if (busy || !files.length) return;
  const file = files[0];
  if (files.length > 1) return message("每次请选择一个音频或视频文件。", true);
  if (!mediaName.test(file.name)) return message("请选择 MP3、M4A、WAV 或支持的视频格式。", true);
  if (!file.size || file.size > maxBytes) return message("文件须大于 0 字节且不超过 512 MB。", true);
  if (!canLeaveEditor()) return;

  resetView();
  selectedFile = file;
  previewUrl = URL.createObjectURL(file);
  showPlayer(file.name, previewUrl, file.size);
  speakerOptions.hidden = false;
  element("template-label").hidden = false;
  element("empty-title").textContent = "文件已选择";
  element("empty-text").textContent = "选择纪要类型，然后点击「转写并生成纪要」。";
  updateControls();
  refreshHistory();
}

function resetView(id) {
  resetReport();
  viewVersion++;
  activeId = id;
  activeJob = undefined;
  speakerPreview = undefined;
  closeEvidence();
  window.scrollTo(0, 0);
  window.history.replaceState(null, "", id ? `#${id}` : window.location.pathname);
  if (player) {
    player.removeAttribute("src");
    player.load();
    player.hidden = true;
  }
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = undefined;
  player = undefined;
  selectedFile = undefined;
  completedResult = undefined;
  sourceEditing = false;
  closeSourceEditor();
  element("correct-source").setAttribute("aria-pressed", "false");
  element("correct-source").textContent = "校对原文";
  screenMessage("correction-status", "");
  speakerNames = {};
  notesRevision = 0;
  clearAnalysis();
  element("source-search").value = "";
  element("speaker-editor").hidden = true;
  element("speaker-editor").open = false;
  screenMessage("speaker-status", "");
  element("empty").hidden = false;
  element("empty-upload").hidden = Boolean(id);
  element("empty-title").textContent = id ? "正在读取记录" : "等待上传录音或录像";
  element("empty-text").textContent = id ? "" : "转写完成后，可以查看纪要、搜索原文或提问。";
  element("summary").hidden = true;
  element("record-kind").hidden = true;
  element("workspace-title").textContent = "纪要";
  element("rename-record").hidden = true;
  element("assign-project").hidden = true;
  element("delete-record").hidden = true;
  element("retry-transcription").hidden = true;
  element("selected").hidden = true;
  speakerOptions.hidden = true;
  element("template-label").hidden = true;
  download.hidden = true;
  element("export-transcript").hidden = true;
  download.dataset.filename = "";
  segments.replaceChildren();
  message("");
  screenMessage("upload-feedback", "");
  updateControls();
}

function showPlayer(filename, url, size) {
  player = audioName.test(filename) ? audioPlayer : videoPlayer;
  player.src = url;
  player.hidden = false;
  const selected = element("selected");
  selected.textContent = `${filename} · ${(size / 1024 / 1024).toFixed(2)} MB`;
  selected.hidden = false;
  element("empty-upload").hidden = true;
}

for (const media of [videoPlayer, audioPlayer]) {
  media.addEventListener("play", stopEvidencePlayback);
  media.addEventListener("timeupdate", () => {
    if (speakerPreview?.player === media && media.currentTime >= speakerPreview.end) {
      media.pause();
      speakerPreview = undefined;
    }
  });
}

for (const id of ["new-meeting", "empty-upload"]) {
  element(id).addEventListener("click", () => input.click());
}
input.addEventListener("change", () => {
  showFile(input.files);
  input.value = "";
});
for (const eventName of ["dragenter", "dragover"]) {
  drop.addEventListener(eventName, (event) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = busy ? "none" : "copy";
    if (!busy) drop.classList.add("over");
  });
}
drop.addEventListener("dragleave", (event) => {
  if (!drop.contains(event.relatedTarget)) drop.classList.remove("over");
});
drop.addEventListener("drop", (event) => {
  event.preventDefault();
  drop.classList.remove("over");
  showFile(event.dataTransfer.files);
});
for (const eventName of ["dragover", "drop"]) {
  window.addEventListener(eventName, (event) => {
    if (event.dataTransfer?.types.includes("Files")) event.preventDefault();
  });
}

function sendFile(file) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const query = new URLSearchParams({ filename: file.name, template: template.value, auto_analyze: "true" });
    if (speakerCount.value) query.set("speakers", speakerCount.value);
    xhr.open("POST", `/api/transcriptions?${query}`);
    xhr.setRequestHeader("Content-Type", "application/octet-stream");
    xhr.responseType = "json";
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        progress.value = Math.round(event.loaded / event.total * 100);
        message(`正在传给本机服务 · ${progress.value}%`);
      }
    };
    xhr.onload = () => {
      if (xhr.status === 202 && xhr.response?.id) resolve(xhr.response);
      else reject(new Error(xhr.response?.detail || "本机服务未接受文件。"));
    };
    xhr.onerror = () => reject(new Error("无法连接本机服务，请检查服务是否运行。"));
    xhr.send(file);
  });
}

const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function watchRecord(id, version) {
  let failures = 0;
  while (version === viewVersion) {
    try {
      const job = await requestJson(`/api/transcriptions/${id}`);
      if (version !== viewVersion) return;
      failures = 0;
      if (!activeJob) {
        showPlayer(job.filename, `/api/history/${id}/media`, job.size);
        download.dataset.filename = job.filename;
        element("workspace-title").textContent = job.title;
        element("rename-record").hidden = false;
        const kind = element("record-kind");
        kind.textContent = job.template === "interview" ? "访谈纪要" : "会议纪要";
        kind.hidden = false;
        element("notes-heading").textContent = job.template === "interview" ? "访谈概览" : "会议概览";
        element("points-heading").textContent = job.template === "interview" ? "核心观点" : "关键要点";
      }
      activeJob = job;
      showProject();
      const processing = recordProcessing(job);
      element("delete-record").hidden = processing;
      if (job.status === "failed") {
        element("empty-title").textContent = "转写失败";
        element("empty-text").textContent = "可以直接重试转写。";
        message(job.message, true);
        element("retry-transcription").hidden = false;
        refreshHistory();
        return;
      }
      if (job.status === "complete") {
        if (!completedResult) {
          speakerNames = job.speaker_names || {};
          const corrections = job.source_corrections || {};
          const corrected = job.result.segments.map((row) => ({...row, text: corrections[row.id] ?? row.text}));
          renderTranscript({ task_id: job.task_id, ...job.result, segments: corrected }, id);
          message(job.result.segments.length ? "" : "没有识别到语音。");
        }
        if (!documentId) {
          refreshHistory();
          return;
        }
        if (job.analysis && !completedAnalysis) {
          notesRevision = job.notes_revision || 0;
          renderAnalysis(job.edited_analysis || job.analysis);
        }
        if (job.analysis_status === "running") {
          renderNotesState(job);
        } else if (job.analysis) {
          notesRevision = job.notes_revision || 0;
          renderAnalysis(job.edited_analysis || job.analysis);
          renderNotesState(job);
          refreshHistory();
          return;
        } else if (job.analysis_status === "failed") {
          renderNotesState(job);
          refreshHistory();
          return;
        } else if (job.analysis_status === "pending") {
          generateNotes();
          return;
        }
      } else {
        element("empty-title").textContent = "正在转写";
        element("empty-text").textContent = stateLabels[job.status] || "正在处理…";
        message(element("empty-text").textContent);
      }
    } catch (error) {
      if (version !== viewVersion) return;
      if (error.status === 404 || ++failures >= 3) {
        message(error.message, true);
        if (!completedResult) {
          element("empty-title").textContent = "无法打开记录";
          element("empty-text").textContent = "可在历史记录中重新打开。";
        }
        return;
      }
    }
    await pause(1800);
  }
}

function openRecord(id) {
  if (busy || !canLeaveEditor()) return;
  resetView(id);
  watchRecord(id, viewVersion);
  refreshHistory();
}

function historyLabel(record) {
  if (record.status === "failed") return "转写失败";
  if (record.status !== "complete") return "转写中";
  if (record.analysis_status === "running") return "生成纪要中";
  if (record.notes_stale) return "原文已校对 · 待更新纪要";
  if (record.analysis_status === "failed") return "纪要失败";
  return record.analysis_status === "complete" ? "已完成" : "已转写";
}

function recordProcessing(record) {
  return Boolean(stateLabels[record.status]) || record.analysis_status === "running";
}

async function refreshHistory() {
  try {
    historyRecords = await requestJson("/api/history");
    renderHistory();
  } catch {
    screenMessage("history-status", "暂时无法读取历史记录。", true);
  }
}

function renderHistory() {
  const filter = element("project-filter");
  const previous = filter.value;
  const projects = [...new Set(historyRecords.map((record) => record.project).filter(Boolean))].sort();
  filter.hidden = !projects.length;
  filter.replaceChildren(new Option("全部会议", ""), ...projects.map((project) => new Option(project, project)));
  if (projects.includes(previous)) filter.value = previous;
  const records = historyRecords.filter((record) => !filter.value || record.project === filter.value);
  const rows = records.map((record) => {
    const row = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "history-open";
    button.setAttribute("aria-pressed", String(record.id === activeId));
    const title = document.createElement("strong");
    title.textContent = record.title;
    title.title = record.title;
    const detail = document.createElement("span");
    const date = new Date(record.created_at).toLocaleString(undefined, { dateStyle: "short", timeStyle: "short" });
    detail.textContent = [date, historyLabel(record), record.project].filter(Boolean).join(" · ");
    button.append(title, detail);
    button.addEventListener("click", () => openRecord(record.id));
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "history-delete";
    remove.disabled = recordProcessing(record) || deletingRecords.has(record.id);
    remove.title = recordProcessing(record) ? "处理完成后可以删除" : "删除会议";
    remove.setAttribute("aria-label", `删除会议：${record.title}`);
    remove.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 10v6m4-6v6"/></svg>';
    remove.addEventListener("click", () => deleteMeetingRecord(record));
    row.append(button, remove);
    return row;
  });
  element("history-list").replaceChildren(...rows);
  screenMessage("history-status", rows.length ? "" : "上传后的记录会保存在这里。");
}

element("project-filter").addEventListener("change", renderHistory);

function showProject() {
  const button = element("assign-project");
  button.hidden = !activeJob?.filename;
  button.textContent = activeJob?.project ? `项目 · ${activeJob.project}` : "归入项目";
}

element("assign-project").addEventListener("click", async () => {
  const id = activeId;
  const current = activeJob?.project || "";
  const name = window.prompt("输入项目名称。同名会议归为一组，清空可移出项目。", current);
  if (name == null || name.trim() === current) return;
  try {
    const result = await requestJson(`/api/history/${id}/project`, "PATCH", { name });
    if (activeId === id) {
      activeJob.project = result.project;
      showProject();
    }
    refreshHistory();
  } catch (error) {
    message(error.message, true);
  }
});

element("rename-record").addEventListener("click", async () => {
  const id = activeId;
  if (!activeJob || busy) return;
  const title = window.prompt("记录标题", activeJob.title)?.trim();
  if (!title || title === activeJob.title) return;
  try {
    const result = await requestJson(`/api/history/${id}`, "PATCH", { title });
    if (id === activeId) {
      activeJob.title = result.title;
      renderRecordTitle();
    }
    refreshHistory();
  } catch (error) {
    if (id === activeId) message(error.message, true);
  }
});

async function deleteMeetingRecord(record) {
  if (!record || busy || deletingRecords.has(record.id) || recordProcessing(record)) return;
  const { id, title } = record;
  if (!window.confirm(`永久删除「${title}」以及项目内的音视频副本、转写和纪要？`)) return;
  deletingRecords.add(id);
  renderHistory();
  const mediaPlayer = id === activeId ? player : undefined;
  if (id === activeId) closeEvidence();
  const mediaUrl = mediaPlayer?.getAttribute("src");
  if (mediaUrl) {
    mediaPlayer.removeAttribute("src");
    mediaPlayer.load();
  }
  let errorMessage;
  try {
    await requestJson(`/api/history/${id}`, "DELETE");
    if (id === activeId) resetView();
    historyRecords = historyRecords.filter((item) => item.id !== id);
  } catch (error) {
    if (id === activeId && mediaUrl) mediaPlayer.src = mediaUrl;
    errorMessage = error.message;
  }
  deletingRecords.delete(id);
  renderHistory();
  if (errorMessage) screenMessage("history-status", errorMessage, true);
  else refreshHistory();
}

element("delete-record").addEventListener("click", () => {
  if (activeJob) deleteMeetingRecord({ ...activeJob, id: activeId });
});

element("retry-transcription").addEventListener("click", async () => {
  const id = activeId;
  const retry = element("retry-transcription");
  retry.disabled = true;
  try {
    await postJson(`/api/transcriptions/${id}/retry`, {});
    if (id === activeId) openRecord(id);
  } catch (error) {
    if (id === activeId) message(error.message, true);
  } finally {
    retry.disabled = false;
  }
});

function timestamp(seconds) {
  const tenths = Math.round(seconds * 10);
  const minutes = Math.floor(tenths / 600);
  const rest = (tenths % 600 / 10).toFixed(1).padStart(4, "0");
  return `${String(minutes).padStart(2, "0")}:${rest}`;
}

function renderTranscript(result, id) {
  clearAnalysis();
  completedResult = result;
  documentId = result.segments.length ? id : undefined;
  element("ai-panel").hidden = !documentId;
  renderRecordTitle();
  element("empty").hidden = result.segments.length > 0;
  if (!result.segments.length) {
    element("empty-title").textContent = "没有识别到可转写的语音";
    element("empty-text").textContent = "请换一段有清晰人声的录音或录像。";
  }
  download.hidden = false;
  element("export-transcript").hidden = false;
  renderSourceRows();
  renderSpeakerEditor();
}

function renderSourceRows() {
  const term = element("source-search").value.trim();
  const escaped = term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const pattern = term ? new RegExp(escaped, "giu") : null;
  searchMatches = [];
  searchIndex = -1;
  segments.replaceChildren();
  for (const segment of completedResult.segments) {
    const row = document.createElement("li");
    row.id = segment.id;
    row.dataset.seekTime = segment.start_seconds;
    const time = document.createElement("button");
    time.type = "button";
    time.className = "time";
    time.textContent = timestamp(segment.start_seconds);
    time.setAttribute("aria-label", `跳到 ${time.textContent}`);
    time.addEventListener("click", () => {
      if (!player || player.error) return message("当前浏览器无法播放此文件。", true);
      speakerPreview = undefined;
      stopEvidencePlayback();
      player.currentTime = segment.start_seconds;
      player.play().catch(() => {});
    });
    const line = document.createElement("span");
    let matched = false;
    if (segment.speaker != null) {
      const speaker = document.createElement("strong");
      speaker.className = "speaker-label";
      matched = appendHighlighted(speaker, speakerLabel(segment.speaker), pattern);
      line.append(speaker);
    }
    if (appendHighlighted(line, segment.text, pattern) || matched) searchMatches.push(row);
    if (sourceEditing) {
      const actions = document.createElement("div");
      actions.className = "source-row-actions";
      const edit = document.createElement("button");
      edit.type = "button";
      edit.className = "secondary source-edit-toggle";
      edit.textContent = "校对";
      edit.setAttribute("aria-label", `校对 ${time.textContent}`);
      edit.addEventListener("click", () => openSourceEditor(segment, row));
      actions.append(time, edit);
      row.append(actions, line);
    } else {
      row.append(time, line);
    }
    segments.append(row);
  }
  if (searchMatches.length) moveSearch(1);
  else updateSearchCount(term);
}

function closeSourceEditor() {
  sourceEditor?.form.remove();
  sourceEditor = undefined;
  element("source-search").disabled = false;
}

function openSourceEditor(segment, row) {
  if (!canLeaveEditor()) return;
  closeSourceEditor();
  const form = document.createElement("form");
  form.className = "source-edit-form";
  const input = noteInput(form, `${timestamp(segment.start_seconds)} 原文`, segment.text,
    { multiline: true, required: true, limit: 4000 });
  const save = document.createElement("button");
  save.textContent = "保存校对";
  const cancel = document.createElement("button");
  cancel.type = "button";
  cancel.className = "secondary";
  cancel.textContent = "取消";
  cancel.addEventListener("click", () => {
    if (canLeaveEditor()) closeSourceEditor();
  });
  const message = document.createElement("p");
  message.className = "status error";
  message.setAttribute("role", "status");
  form.append(save, " ", cancel, message);
  row.append(form);
  sourceEditor = { form, input, text: segment.text };
  element("source-search").disabled = true;
  input.focus();
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const version = viewVersion;
    save.disabled = true;
    input.disabled = true;
    cancel.disabled = true;
    try {
      const data = await requestJson(`/api/documents/${documentId}/segments/${segment.id}`, "PUT", {
        text: input.value, revision: activeJob?.source_revision || 0,
      });
      if (version !== viewVersion) return;
      const changed = data.revision !== (activeJob?.source_revision || 0);
      activeJob.source_revision = data.revision;
      segment.text = data.text;
      closeSourceEditor();
      renderSourceRows();
      element(segment.id)?.scrollIntoView({ block: "nearest" });
      if (changed) loadQuestions();
      renderNotesState(activeJob);
      screenMessage("correction-status", data.notes_stale ? "原文已保存，可到纪要页重新生成。" : "原文已保存。");
      refreshHistory();
    } catch (error) {
      if (version === viewVersion) message.textContent = error.message;
    } finally {
      save.disabled = false;
      input.disabled = false;
      cancel.disabled = false;
    }
  });
}

element("correct-source").addEventListener("click", () => {
  if (!canLeaveEditor()) return;
  closeSourceEditor();
  sourceEditing = !sourceEditing;
  const toggle = element("correct-source");
  toggle.textContent = sourceEditing ? "退出校对" : "校对原文";
  toggle.setAttribute("aria-pressed", String(sourceEditing));
  renderSourceRows();
});

function appendHighlighted(container, text, pattern) {
  let offset = 0;
  for (const match of pattern ? text.matchAll(pattern) : []) {
    container.append(text.slice(offset, match.index));
    const mark = document.createElement("mark");
    mark.textContent = match[0];
    container.append(mark);
    offset = match.index + match[0].length;
  }
  container.append(text.slice(offset));
  return offset > 0;
}

function updateSearchCount(term) {
  element("previous-match").disabled = !searchMatches.length;
  element("next-match").disabled = !searchMatches.length;
  element("search-count").textContent = searchMatches.length
    ? `${searchIndex + 1} / ${searchMatches.length} 段` : term ? "未找到匹配" : "";
}

function moveSearch(direction) {
  if (!searchMatches.length) return;
  searchMatches[searchIndex]?.classList.remove("search-current");
  searchIndex = (searchIndex + direction + searchMatches.length) % searchMatches.length;
  const match = searchMatches[searchIndex];
  match.classList.add("search-current");
  match.scrollIntoView({ block: "nearest" });
  updateSearchCount(element("source-search").value.trim());
}

element("source-search").addEventListener("input", renderSourceRows);
element("source-search").addEventListener("keydown", (event) => {
  if (event.key === "Enter") moveSearch(event.shiftKey ? -1 : 1);
});
element("previous-match").addEventListener("click", () => moveSearch(-1));
element("next-match").addEventListener("click", () => moveSearch(1));

const speakerLabel = (speaker) => speakerNames[speaker] || `发言人 ${speaker}`;

function renderSpeakerEditor() {
  const ids = [...new Set(completedResult.segments.map((segment) => segment.speaker).filter((speaker) => speaker != null))];
  element("speaker-editor").hidden = !ids.length;
  const fields = element("speaker-fields");
  fields.replaceChildren();
  for (const speaker of ids) {
    const row = document.createElement("form");
    row.className = "speaker-row";
    const name = document.createElement("input");
    name.value = speakerNames[speaker] || "";
    name.placeholder = `发言人 ${speaker}`;
    name.setAttribute("aria-label", name.placeholder);
    name.maxLength = 80;
    const save = document.createElement("button");
    save.textContent = "保存";
    save.className = "secondary";
    const speakerSegments = completedResult.segments.filter((segment) => segment.speaker === speaker);
    const sample = speakerSegments.find((segment) => segment.end_seconds - segment.start_seconds >= 3)
      || speakerSegments[0];
    const listen = document.createElement("button");
    listen.type = "button";
    listen.className = "secondary";
    listen.textContent = "试听";
    listen.setAttribute("aria-label", `试听 ${speakerLabel(speaker)}`);
    listen.addEventListener("click", async () => {
      if (!player?.readyState || player.error || !Number.isFinite(sample.start_seconds)) {
        screenMessage("speaker-status", "录音尚未就绪，请稍后再试听。", true);
        return;
      }
      const audio = player;
      stopEvidencePlayback();
      speakerPreview = { player: audio, end: Math.min(sample.start_seconds + 12, sample.end_seconds) };
      audio.currentTime = sample.start_seconds;
      try {
        await audio.play();
      } catch {
        if (player === audio) screenMessage("speaker-status", "无法播放这段录音。", true);
      }
    });
    row.append(name, listen, save);
    row.addEventListener("submit", async (event) => {
      event.preventDefault();
      const version = viewVersion;
      const id = documentId;
      save.disabled = true;
      try {
        const updated = await requestJson(`/api/documents/${id}/speakers/${encodeURIComponent(speaker)}`,
          "PUT", { name: name.value });
        if (version !== viewVersion) return;
        if (updated[speaker]) speakerNames[speaker] = updated[speaker];
        else delete speakerNames[speaker];
        if (!sourceEditor) renderSourceRows();
        screenMessage("speaker-status", "发言人名称已保存。");
      } catch (error) {
        if (version === viewVersion) screenMessage("speaker-status", error.message, true);
      } finally {
        save.disabled = false;
      }
    });
    fields.append(row);
  }
}
start.addEventListener("click", async () => {
  if (busy || !selectedFile) return;
  if (!speakerCount.checkValidity()) {
    speakerOptions.open = true;
    speakerCount.reportValidity();
    return;
  }
  busy = true;
  updateControls();
  progressBox.hidden = false;
  progress.value = 0;
  element("empty-title").textContent = "正在转写";
  element("empty-text").textContent = "转写完成后会自动生成 AI 纪要。";
  message("正在传给本机服务…");
  let upload;
  try {
    upload = await sendFile(selectedFile);
  } catch (error) {
    element("empty-title").textContent = "上传失败";
    element("empty-text").textContent = "请重试上传或更换文件。";
    message(error.message, true);
  } finally {
    busy = false;
    progressBox.hidden = true;
    updateControls();
  }
  if (upload) {
    openRecord(upload.id);
    const notices = {
      record: "相同文件已有记录，已为你打开。",
      transcript: "已复用已有转写，将生成另一种纪要。",
      processing: "相同文件正在转写，已打开处理中的记录。转写完成后可上传同一文件选择另一种纪要。",
    };
    screenMessage("upload-feedback", notices[upload.reuse] || "");
  }
});

download.addEventListener("click", () => {
  if (!completedResult) return;
  saveFile(JSON.stringify(completedResult, null, 2), "application/json",
    download.dataset.filename.replace(mediaName, ".transcript.json"));
});
element("export-transcript").addEventListener("click", () => {
  if (!completedResult) return;
  const lines = completedResult.segments.map((segment) => {
    const speaker = segment.speaker == null ? "" : ` ${speakerLabel(segment.speaker)}`;
    return `[${timestamp(segment.start_seconds)}]${speaker} ${segment.text}`;
  });
  saveFile(lines.join("\n") + "\n", "text/plain;charset=utf-8",
    download.dataset.filename.replace(mediaName, ".transcript.txt"));
});

function saveFile(text, type, filename) {
  const blob = new Blob([text], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function screenMessage(id, text, error = false) {
  const target = element(id);
  target.textContent = text;
  target.classList.toggle("error", error);
  target.hidden = !text;
}

async function requestJson(path, method = "GET", body) {
  const response = await fetch(path, body === undefined ? { method } : {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (response.status === 204) return;
  const payload = await response.json();
  if (!response.ok) {
    const error = new Error(typeof payload.detail === "string" ? payload.detail : "输入格式或长度不符合要求。");
    error.status = response.status;
    throw error;
  }
  return payload;
}

const postJson = (path, body) => requestJson(path, "POST", body);

function clearAnalysis() {
  documentId = undefined;
  completedAnalysis = undefined;
  analysisPending = false;
  questionPending = false;
  questionLoad++;
  element("ai-panel").hidden = true;
  element("analyze").hidden = true;
  element("previous-notes").hidden = true;
  element("edit-notes").hidden = true;
  element("copy-notes").hidden = true;
  element("export-notes").hidden = true;
  const editor = element("notes-editor");
  editor.hidden = true;
  editor.dataset.dirty = "";
  element("save-notes").disabled = false;
  element("ask").disabled = false;
  element("notes").hidden = true;
  element("question-turns").replaceChildren();
  element("question-progress").hidden = true;
  screenMessage("question-status", "");
  element("ask-input").value = "";
  selectView("notes");
  renderSuggestions([]);
  screenMessage("ai-status", "");
  screenMessage("copy-status", "");
}

function selectView(view) {
  for (const button of document.querySelectorAll("[data-view]")) {
    const selected = button.dataset.view === view;
    button.setAttribute("aria-pressed", String(selected));
    element(`view-${button.dataset.view}`).hidden = !selected;
  }
}
for (const button of document.querySelectorAll("[data-view]")) {
  button.addEventListener("click", () => {
    closeEvidence();
    selectView(button.dataset.view);
    if (button.dataset.view === "ask" && !questionPending) loadQuestions();
    element("view-" + button.dataset.view).scrollIntoView({ block: "start" });
  });
}

function revealSource(id) {
  const source = document.getElementById(id);
  if (!source) return;
  selectView("source");
  segments.querySelector(".cited")?.classList.remove("cited");
  source.classList.add("cited");
  source.scrollIntoView({ block: "center", behavior: "smooth" });
  if (source.dataset.seekTime && player && !player.error) {
    const media = player;
    const seek = () => {
      if (player === media) media.currentTime = Number(source.dataset.seekTime);
    };
    if (media.readyState) seek();
    else media.addEventListener("loadedmetadata", seek, { once: true });
  }
}

function stopEvidencePlayback() {
  for (const media of [element("evidence-video"), element("evidence-audio")]) {
    media.pause();
  }
}

for (const media of [element("evidence-video"), element("evidence-audio")]) {
  media.addEventListener("play", () => {
    speakerPreview = undefined;
    player?.pause();
  });
}

function closeEvidence(restoreFocus = false) {
  element("playback-status").textContent = "";
  evidenceTrigger?.removeAttribute("aria-current");
  stopEvidencePlayback();
  for (const media of [element("evidence-video"), element("evidence-audio")]) {
    media.hidden = true;
    media.ontimeupdate = null;
    media.onloadedmetadata = null;
    media.onerror = null;
    if (media.hasAttribute("src")) {
      media.removeAttribute("src");
      media.load();
    }
  }
  element("evidence-panel").hidden = true;
  currentEvidence = undefined;
  if (restoreFocus) evidenceTrigger?.focus();
  evidenceTrigger = undefined;
}

element("close-evidence").addEventListener("click", () => closeEvidence(true));
element("open-evidence-source").addEventListener("click", () => {
  const item = currentEvidence;
  if (!item) return;
  closeEvidence();
  revealSource(item.segment_id);
  document.getElementById(item.segment_id)?.querySelector("button")?.focus({ preventScroll: true });
});

function openEvidence(item, trigger, playClip = false) {
  closeEvidence();
  currentEvidence = item;
  evidenceTrigger = trigger;
  trigger?.setAttribute("aria-current", "true");
  element("evidence-meta").textContent = [
    item.title, item.speaker, Number.isFinite(item.start_seconds) ? timestamp(item.start_seconds) : "",
  ].filter(Boolean).join(" · ");
  element("evidence-text").textContent = item.text;
  const record = activeJob;
  if (record?.filename && Number.isFinite(item.start_seconds)) {
    player?.pause();
    speakerPreview = undefined;
    const media = element(audioName.test(record.filename) ? "evidence-audio" : "evidence-video");
    media.onloadedmetadata = () => { media.currentTime = item.start_seconds; };
    media.onerror = () => {
      media.hidden = true;
      element("playback-status").textContent = "录音加载失败，仍可核对下方原文。";
    };
    media.src = `/api/history/${activeId}/media`;
    media.hidden = false;
    if (playClip) {
      media.ontimeupdate = () => {
        if (media.currentTime >= item.end_seconds) {
          media.pause();
          media.ontimeupdate = null;
        }
      };
      media.play().catch(() => {
        if (currentEvidence === item && !media.error)
          element("playback-status").textContent = "请点击播放器中的播放键。";
      });
    }
  }
  element("evidence-panel").hidden = false;
  element("evidence-heading").focus({ preventScroll: true });
  element("evidence-panel").scrollIntoView({ block: "nearest" });
}

function addCitations(container, ids, sources, playClip = false) {
  const items = sources || ids.flatMap((id) => {
    const segment = completedResult?.segments.find((item) => item.id === id);
    if (!segment) return [];
    return [{
      record_id: activeId, segment_id: id, title: activeJob?.title,
      start_seconds: segment.start_seconds, end_seconds: segment.end_seconds, text: segment.text,
      speaker: segment.speaker == null ? "" : speakerLabel(segment.speaker),
    }];
  });
  for (const item of items) {
    if (item.record_id !== activeId) continue;
    const citation = document.createElement("button");
    citation.type = "button";
    citation.className = "secondary citation";
    const label = Number.isFinite(item.start_seconds) ? timestamp(item.start_seconds) : "原文";
    const playable = playClip && activeJob?.filename && Number.isFinite(item.start_seconds);
    citation.textContent = playable ? "▶ " + label : label;
    citation.title = item.text;
    citation.setAttribute("aria-label", (playable ? "播放原声 " : "查看出处 ") + label);
    citation.addEventListener("click", () => openEvidence(item, citation, playable));
    container.append(citation);
  }
}

const noteGroups = [
  ["decisions", "decisions", "已定决策"],
  ["action-items", "action_items", "待办"],
  ["open-issues", "open_issues", "未决问题"],
  ["interview-qa", "interview_qa", "访谈问答"],
  ["sections", "sections", "内容脉络"],
  ["points", "points", "关键要点"],
  ["follow-ups", "follow_ups", "后续事项"],
];
const groupTitle = (field, label) => field === "points" && activeJob?.template === "interview" ? "核心观点" : label;

function actionDetails(item) {
  return `负责人：${item.owner || "待确认"} · 截止时间：${item.due || "待确认"}`;
}

function renderAnalysis(analysis) {
  completedAnalysis = analysis;
  renderRecordTitle();
  element("overview").textContent = analysis.summary;
  for (const [id, field] of noteGroups) renderNotesList(id, analysis[field] || []);
  renderNoteIndex(analysis);
  renderSuggestions(analysis.questions || []);
  element("notes").hidden = false;
  element("edit-notes").hidden = false;
  element("copy-notes").hidden = false;
  element("export-notes").hidden = false;
}

function renderRecordTitle() {
  const defaultTitle = activeJob?.filename.replace(mediaName, "");
  const title = activeJob?.title;
  element("workspace-title").textContent = completedAnalysis?.title || title || "纪要";
  const summary = element("summary");
  if (!completedResult) return;
  const details = [timestamp(completedResult.duration_seconds), `转写 ${completedResult.segments.length} 段`];
  if (completedAnalysis?.sections?.length) details.push(`${completedAnalysis.sections.length} 个章节`);
  if (completedAnalysis?.title && title && title !== defaultTitle && title !== completedAnalysis.title) {
    details.push(`记录名：${title}`);
  }
  summary.textContent = details.join(" · ");
  summary.hidden = false;
}

function renderNoteIndex(analysis) {
  const list = element("note-index-list");
  list.replaceChildren();
  for (const [id, field, label] of noteGroups) {
    const items = analysis[field] || [];
    if (!items.length) continue;
    if (field !== "sections") {
      list.append(noteIndexItem(groupTitle(field, label), `${items.length} 条`, element(`${id}-group`)));
      continue;
    }
    const sectionRows = element(id).children;
    for (const [index, item] of items.entries()) {
      const times = item.evidence_ids.map((id) => Number(element(id)?.dataset.seekTime)).filter(Number.isFinite);
      const firstTime = times.length ? timestamp(Math.min(...times)) : "";
      list.append(noteIndexItem(item.title || `第 ${index + 1} 节`, firstTime, sectionRows[index]));
    }
  }
  element("note-index").hidden = !list.childElementCount;
}

function noteIndexItem(title, detail, target) {
  const item = document.createElement("li");
  const button = document.createElement("button");
  button.type = "button";
  const label = document.createElement("span");
  label.textContent = title;
  button.append(label);
  if (detail) {
    const meta = document.createElement("small");
    meta.textContent = detail;
    button.append(meta);
  }
  button.addEventListener("click", () => {
    target.tabIndex = -1;
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: "start" });
  });
  item.append(button);
  return item;
}

function renderNotesList(id, items) {
  element(`${id}-group`).hidden = !items.length;
  const list = element(id);
  list.replaceChildren();
  for (const item of items) {
    const row = document.createElement("li");
    if (item.title) {
      const title = document.createElement("h4");
      title.textContent = item.title;
      row.append(title);
    }
    const content = document.createElement("p");
    content.textContent = item.text;
    row.append(content);
    if (id === "action-items") {
      const details = document.createElement("p");
      details.className = "action-details";
      details.textContent = actionDetails(item);
      row.append(details);
    }
    const sources = document.createElement("div");
    sources.className = "note-sources";
    addCitations(sources, item.evidence_ids);
    if (sources.childElementCount) row.append(sources);
    list.append(row);
  }
}

function notesMarkdown(analysis) {
  const parts = [`# ${analysis.title || "会议纪要"}`, analysis.summary];
  for (const [, field, label] of noteGroups) {
    const items = analysis[field] || [];
    if (!items.length) continue;
    const bullets = items.map((item) => {
      const stamps = item.evidence_ids.map((id) => element(id)?.querySelector(".time")?.textContent).filter(Boolean);
      const title = item.title ? `${item.title}：` : "";
      const details = field === "action_items" ? `\n  ${actionDetails(item)}` : "";
      const evidence = stamps.length ? `\n  出处：${stamps.join("、")}` : "";
      return `- ${title}${item.text.replaceAll("\n", "\n  ")}${details}${evidence}`;
    });
    parts.push(`## ${groupTitle(field, label)}\n${bullets.join("\n")}`);
  }
  return parts.join("\n\n") + "\n";
}

element("copy-notes").addEventListener("click", async () => {
  const analysis = completedAnalysis;
  if (!analysis) return;
  try {
    await navigator.clipboard.writeText(notesMarkdown(analysis));
    if (analysis === completedAnalysis) screenMessage("copy-status", "纪要已复制。");
  } catch {
    if (analysis === completedAnalysis) screenMessage("copy-status", "无法访问剪贴板，请选中纪要文字手动复制。", true);
  }
});
element("export-notes").addEventListener("click", () => {
  if (!completedAnalysis) return;
  const title = (activeJob?.title || "纪要").replace(/[<>:"/\\|?*\u0000-\u001f]/g, "_");
  saveFile(notesMarkdown(completedAnalysis), "text/markdown;charset=utf-8", `${title}.md`);
});
element("previous-notes").addEventListener("click", () => {
  if (activeJob?.previous_analysis) {
    saveFile(notesMarkdown(activeJob.previous_analysis), "text/markdown;charset=utf-8", "上一版纪要.md");
  }
});

function notesOutdated(job) {
  return Boolean(job?.analysis && (job.source_revision || 0) !== (job.analysis_source_revision || 0));
}

function showAnalysisProgress(job) {
  const progress = job.analysis_progress;
  let text = "正在生成纪要，你可以继续查看原文。";
  if (progress?.total > 1) {
    text = progress.stage === "merging"
      ? `已整理 ${progress.total}/${progress.total} 段，正在汇总纪要。`
      : `已整理 ${progress.completed}/${progress.total} 段，正在处理下一段。`;
  }
  screenMessage("ai-status", text);
}

function analysisFailureText(job) {
  const error = job.analysis_message || "生成纪要失败。";
  const progress = job.analysis_progress;
  if (!progress?.completed || progress.total <= 1) return error;
  return progress.stage === "merging" ? `${error} 已保存所有分段，重试时只重新汇总。`
    : `${error} 已保存 ${progress.completed}/${progress.total} 段，重试将从下一段继续。`;
}

function renderNotesState(job) {
  const retry = element("analyze");
  element("previous-notes").hidden = !job.previous_analysis;
  if (job.analysis_status === "running") {
    retry.hidden = true;
    showAnalysisProgress(job);
  } else if (notesOutdated(job)) {
    retry.textContent = "用校对稿重新生成";
    retry.hidden = false;
    const error = job.analysis_status === "failed" && analysisFailureText(job);
    screenMessage("ai-status", error ? `${error} 当前仍显示上一版纪要。`
      : "原文已校对。当前纪要仍是上一版，可以按校对稿重新生成。", Boolean(error));
  } else if (job.analysis) {
    retry.textContent = job.analysis_status === "failed" ? "重试生成纪要" : "重新生成纪要";
    retry.hidden = false;
    retry.classList.add("secondary");
    if (job.analysis_status === "failed") {
      screenMessage("ai-status", `${analysisFailureText(job)} 当前仍显示上一版纪要。`, true);
      return;
    }
    screenMessage("ai-status", "");
  } else if (job.analysis_status === "failed") {
    retry.textContent = "重试生成纪要";
    retry.hidden = false;
    screenMessage("ai-status", analysisFailureText(job), true);
  }
}

function sourceEditDirty() {
  return Boolean(sourceEditor && sourceEditor.input.value !== sourceEditor.text);
}

function canLeaveEditor() {
  const editor = element("notes-editor");
  if (!editor.hidden && editor.dataset.dirty) return window.confirm("放弃尚未保存的纪要修改？");
  return !sourceEditDirty() || window.confirm("放弃尚未保存的原文校对？");
}

function closeEditor() {
  const editor = element("notes-editor");
  editor.hidden = true;
  editor.dataset.dirty = "";
  element("notes").hidden = false;
  for (const id of ["edit-notes", "copy-notes", "export-notes"]) element(id).hidden = false;
  if (activeJob) renderNotesState(activeJob);
}

let noteControls;
function noteInput(container, labelText, value, { multiline = false, required = false, limit } = {}) {
  const label = document.createElement("label");
  label.textContent = labelText;
  const control = document.createElement(multiline ? "textarea" : "input");
  control.value = value || "";
  control.required = required;
  control.maxLength = limit;
  if (multiline) control.rows = 3;
  label.append(control);
  container.append(label);
  return control;
}

element("edit-notes").addEventListener("click", () => {
  if (!completedAnalysis) return;
  const fields = element("note-fields");
  fields.replaceChildren();
  noteControls = {
    title: noteInput(fields, "纪要标题", completedAnalysis.title, { required: true, limit: 300 }),
    summary: noteInput(fields, "概览", completedAnalysis.summary, { multiline: true, required: true, limit: 16000 }),
    groups: {},
  };
  for (const [, field, label] of noteGroups) {
    const items = completedAnalysis[field] || [];
    if (!items.length) continue;
    const group = document.createElement("fieldset");
    const legend = document.createElement("legend");
    legend.textContent = groupTitle(field, label);
    group.append(legend);
    noteControls.groups[field] = items.map((item, index) => {
      const row = document.createElement("div");
      row.className = "edit-row";
      const controls = {};
      if (item.title !== undefined) controls.title = noteInput(row, "条目标题", item.title, { limit: 300 });
      controls.text = noteInput(row, `第 ${index + 1} 条`, item.text, { multiline: true, required: true, limit: 8000 });
      if (field === "action_items") {
        controls.owner = noteInput(row, "负责人", item.owner, { limit: 120 });
        controls.due = noteInput(row, "截止时间", item.due, { limit: 120 });
      }
      group.append(row);
      return controls;
    });
    fields.append(group);
  }
  screenMessage("edit-status", "");
  screenMessage("copy-status", "");
  element("notes").hidden = true;
  for (const id of ["edit-notes", "copy-notes", "export-notes"]) element(id).hidden = true;
  element("analyze").hidden = true;
  element("previous-notes").hidden = true;
  element("notes-editor").hidden = false;
  noteControls.title.focus();
});

const notesEditor = element("notes-editor");
notesEditor.addEventListener("input", () => { notesEditor.dataset.dirty = "true"; });
element("cancel-edit").addEventListener("click", () => {
  if (canLeaveEditor()) closeEditor();
});
notesEditor.addEventListener("submit", async (event) => {
  event.preventDefault();
  const version = viewVersion;
  const save = element("save-notes");
  if (save.disabled) return;
  const groups = Object.fromEntries(Object.entries(noteControls.groups).map(([field, rows]) => [
    field, rows.map((row) => Object.fromEntries(Object.entries(row).map(([key, control]) => [key, control.value]))),
  ]));
  save.disabled = true;
  try {
    const result = await requestJson(`/api/documents/${documentId}/notes`, "PUT", {
      title: noteControls.title.value, summary: noteControls.summary.value, groups, revision: notesRevision,
    });
    if (version !== viewVersion) return;
    notesRevision = result.revision;
    closeEditor();
    renderAnalysis(result.analysis);
    screenMessage("copy-status", "纪要修改已保存。");
  } catch (error) {
    if (version === viewVersion) screenMessage("edit-status", error.message, true);
  } finally {
    if (version === viewVersion) save.disabled = false;
  }
});
window.addEventListener("beforeunload", (event) => {
  if ((!notesEditor.hidden && notesEditor.dataset.dirty) || sourceEditDirty()) {
    event.preventDefault();
    event.returnValue = "";
  }
});

function renderSuggestions(items) {
  const suggestions = element("suggestions");
  suggestions.replaceChildren();
  const questions = ["总结一下"];
  if (completedAnalysis?.decisions?.length) questions.push("会议最后决定了什么？");
  if (completedAnalysis?.action_items?.length) questions.push("有哪些待办，分别由谁负责？");
  if (completedAnalysis?.open_issues?.length) questions.push("哪些问题需要继续确认？");
  questions.push(...items.map((item) => item.question));
  for (const question of new Set(questions)) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary";
    button.textContent = question;
    button.addEventListener("click", () => {
      element("ask-input").value = question;
      askQuestion(question);
    });
    suggestions.append(button);
  }
}

async function generateNotes() {
  if (!documentId || analysisPending || !canLeaveEditor()) return;
  const id = documentId;
  const version = viewVersion;
  const refresh = Boolean(activeJob?.analysis);
  analysisPending = true;
  const retry = element("analyze");
  retry.hidden = true;
  element("delete-record").hidden = true;
  screenMessage("ai-status", "正在根据转写原文生成 AI 纪要。你可以先查看原文。");
  const timer = setInterval(async () => {
    try {
      const job = await requestJson(`/api/transcriptions/${id}`);
      if (version === viewVersion && analysisPending && job.analysis_status === "running") showAnalysisProgress(job);
    } catch {
      // The generation request shows the actual result or error.
    }
  }, 1800);
  try {
    await postJson(`/api/documents/${id}/analysis${refresh ? "?refresh=true" : ""}`, {});
    if (version === viewVersion) watchRecord(id, version);
  } catch (error) {
    if (version === viewVersion && error.status === 409) {
      watchRecord(id, version);
    } else if (version === viewVersion) {
      screenMessage("ai-status", refresh ? `${error.message} 当前仍显示上一版纪要。` : error.message, true);
      retry.hidden = false;
      element("delete-record").hidden = false;
      if (error.status === 502 || error.status === 503) watchRecord(id, version);
    }
  } finally {
    clearInterval(timer);
    if (version === viewVersion) {
      analysisPending = false;
      refreshHistory();
    }
  }
}
element("analyze").addEventListener("click", generateNotes);

function updateQuestionControls() {
  element("ask").disabled = questionPending;
  element("question-progress").hidden = !questionPending;
}

function appendTurn(turn) {
  const item = document.createElement("li");
  const question = document.createElement("p");
  question.className = "asked-question";
  question.textContent = turn.question;
  const reply = document.createElement("div");
  reply.className = "question-answer";
  reply.textContent = turn.answer;
  const citations = document.createElement("div");
  addCitations(citations, turn.evidence_ids, turn.citations);
  if (citations.childElementCount) reply.append(citations);
  item.append(question, reply);
  element("question-turns").append(item);
}

async function loadQuestions() {
  if (!documentId) return;
  const version = viewVersion;
  const request = ++questionLoad;
  element("question-turns").replaceChildren();
  updateQuestionControls();
  screenMessage("question-status", "正在读取问答历史…");
  try {
    const data = await requestJson(`/api/documents/${documentId}/questions`);
    if (version !== viewVersion || request !== questionLoad) return;
    for (const turn of data.turns) appendTurn(turn);
    screenMessage("question-status", "");
  } catch (error) {
    if (version === viewVersion && request === questionLoad) screenMessage("question-status", error.message, true);
  }
}

async function askQuestion(question) {
  if (!documentId || questionPending || !question) return;
  const id = documentId;
  const version = viewVersion;
  questionPending = true;
  updateQuestionControls();
  screenMessage("question-status", "");
  try {
    await postJson(`/api/documents/${id}/questions`, { question, save: true });
    if (version !== viewVersion) return;
    const input = element("ask-input");
    if (input.value.trim() === question) input.value = "";
    await loadQuestions();
    if (version === viewVersion && !element("view-ask").hidden) {
      element("ask-form").scrollIntoView({ block: "nearest" });
    }
  } catch (error) {
    if (version === viewVersion) {
      if (error.status === 409) await loadQuestions();
      if (version === viewVersion) screenMessage("question-status", error.message, true);
    }
  } finally {
    if (version === viewVersion) {
      questionPending = false;
      updateQuestionControls();
    }
  }
}

element("ask-form").addEventListener("submit", (event) => {
  event.preventDefault();
  askQuestion(element("ask-input").value.trim());
});

const initialRecord = window.location.hash.slice(1);
if (/^[0-9a-f]{32}$/.test(initialRecord)) openRecord(initialRecord);
else refreshHistory();

function resetReport() {
  element("photo-name").textContent = "单张 JPG / PNG · 最大 5 MB";
  const preview = element("photo-preview");
  if (preview.src) URL.revokeObjectURL(preview.src);
  preview.removeAttribute("src");
  preview.hidden = element("report-result").hidden = true;
  for (const id of ["photo", "outline"]) element(id).value = "";
  element("report-links").replaceChildren();
  element("report-status").textContent = "";
  reportBusy(false);
}

function reportBusy(busy) {
  element("photo-drop").setAttribute("aria-disabled", String(busy));
  element("report-result").inert = busy;
  for (const id of ["photo", "outline", "recognize", "expand-notes"]) {
    element(id).disabled = busy;
  }
}

const photoDrop = element("photo-drop");
const photoInput = element("photo");
for (const eventName of ["dragenter", "dragover"]) {
  photoDrop.addEventListener(eventName, event => {
    event.preventDefault();
    event.dataTransfer.dropEffect = photoInput.disabled ? "none" : "copy";
    if (!photoInput.disabled) photoDrop.classList.add("over");
  });
}
photoDrop.ondragleave = event => {
  if (!photoDrop.contains(event.relatedTarget)) photoDrop.classList.remove("over");
};
photoDrop.ondrop = event => {
  event.preventDefault();
  photoDrop.classList.remove("over");
  if (photoInput.disabled) return;
  photoInput.files = event.dataTransfer.files;
  previewPhoto();
};
photoInput.onchange = previewPhoto;

function previewPhoto() {
  const file = photoInput.files[0];
  const preview = element("photo-preview");
  if (preview.src) URL.revokeObjectURL(preview.src);
  if (photoInput.files.length !== 1 || !["image/jpeg", "image/png"].includes(file.type)
      || !file.size || file.size > 5000000) {
    photoInput.value = "";
    preview.hidden = true;
    preview.removeAttribute("src");
    element("photo-name").textContent = "请重新选择一张 5 MB 以内的 JPG 或 PNG 照片";
    element("report-status").textContent = "";
    return;
  }
  element("photo-name").textContent = file.name;
  preview.src = URL.createObjectURL(file);
  preview.hidden = false;
  element("report-status").textContent = "请点击识别照片，或手动更新笔记。";
}

async function processNotes(ocr) {
  const version = viewVersion;
  const path = '/api/documents/' + documentId;
  const outline = element("outline");
  const status = element("report-status");
  try {
    const file = element("photo").files[0];
    if (ocr && (!file || file.size > 5000000)) throw Error("请选择 5 MB 以内的照片。");
    if (!ocr && !outline.value.trim()) throw Error("请先填写笔记。");
    if ((ocr ? outline.value : !element("report-result").hidden) && !confirm(ocr ? "覆盖已有笔记？" : "重新生成并覆盖现有报告？")) return;
    reportBusy(true);
    status.textContent = ocr ? "正在识别照片…" : "正在根据会议原文补全…";
    if (ocr) {
      const image = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1]);
        reader.onerror = () => reject(Error("读取图片失败。"));
        reader.readAsDataURL(file);
      });
      if (version !== viewVersion) return;
      const result = await postJson(path + "/handwriting", {image});
      if (version !== viewVersion) return;
      outline.value = result.text;
      status.textContent = "请核对数字、日期和标题，再补全报告。";
      return;
    }
    if (outline.value.length > 6000) throw Error("请将笔记缩短至 6000 字以内。");
    const {sections} = await postJson(path + "/report", {notes: outline.value});
    if (version !== viewVersion) return;
    renderReport(sections);
    status.textContent = "报告已生成。点击时间戳回听对应片段，点击正文即可编辑。";
    element("report-result").scrollIntoView({block:"start"});
  } catch (error) {
    if (version === viewVersion) status.textContent = error.message;
  } finally {
    if (version === viewVersion) reportBusy(false);
  }
}
element("recognize").onclick = () => processNotes(true);
element("expand-notes").onclick = () => processNotes(false);
function renderReport(sections) {
  closeEvidence();
  const container = element("report-links");
  container.replaceChildren();
  for (const {title, body, evidence_ids} of sections) {
    const section = document.createElement("section");
    const heading = document.createElement("h3");
    const paragraph = document.createElement("div");
    heading.textContent = title;
    paragraph.textContent = body;
    for (const field of [heading, paragraph]) {
      field.contentEditable = "plaintext-only";
      field.setAttribute("aria-label", "编辑" + (field === heading ? "标题" : "正文") + title);
    }
    const sources = document.createElement("div");
    sources.className = "report-sources";
    sources.textContent = evidence_ids.length ? (activeJob?.filename ? "回听原声" : "核对原文") : "缺少原文依据";
    addCitations(sources, [...new Set(evidence_ids)], null, true);
    section.append(heading, paragraph, sources);
    container.append(section);
  }
  element("report-result").hidden = false;
}

element("save-report").onclick = () => {
  const markdown = [...element("report-links").children].map(section => {
    const [heading, paragraph, sources] = section.children;
    const times = [...sources.querySelectorAll("button")].map(b => b.textContent.replace("▶ ", ""));
    return "## " + heading.innerText + "\n\n" + paragraph.innerText + "\n\n" + times.join(" · ");
  }).join("\n\n");
  saveFile(markdown, "text/markdown", "report.md");
};
