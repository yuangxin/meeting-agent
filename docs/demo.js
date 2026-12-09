const noteGroups = [
  ["决策", [
    ["支付测试通过后，周五上午上线。取消原定周四的提议。", [7]],
    ["如果支付测试失败，暂停上线并一起处理阻断问题。", [6, 7]],
  ]],
  ["待办", [
    ["Maya · 周三 17:00 前完成支付测试并分享结果。测试覆盖银行卡支付、退款和失败重试。", [2, 3]],
    ["Alex · 更新帮助页和失败重试指引。客服审核草稿后再确定截止时间。", [4, 5]],
  ]],
  ["未决事项", [
    ["免费版用户是否纳入首发，留到下次上线评审决定。", [8, 9]],
  ]],
];

const questions = [
  ["最终什么时候上线？", "团队决定周五上午上线，前提是支付测试通过。周四上午是早期提议，已取消。", [1, 7]],
  ["为什么推迟上线？", "因为银行卡支付、退款和支付失败后的重试还没测完。测试无法通过时，团队会暂停上线。", [2, 6, 7]],
  ["下一步谁负责什么？", "Maya 负责支付测试，周三 17:00 前分享结果。Alex 负责更新帮助页，期限要等客服审核草稿后再确定。", [3, 4, 5]],
  ["免费版用户纳入首发了吗？", "会议尚未决定。团队会在下一次上线评审确定首发范围。", [8, 9]],
  ["会议确定了哪些发布指标？", "会议提到了上线条件和支付测试项，没有给出转化率、故障率等量化发布指标。", []],
];

const byId = (id) => document.getElementById(id);
const viewButtons = document.querySelectorAll("[data-view]");
const evidence = byId("evidence");
const recording = byId("recording");
let segments = [];
let evidenceTrigger;
let selectedSegment;

function formatTime(seconds) {
  const minutes = String(Math.floor(seconds / 60)).padStart(2, "0");
  const remainder = String(Math.floor(seconds % 60)).padStart(2, "0");
  return minutes + ":" + remainder;
}

function seek(index) {
  selectedSegment = index;
  if (recording.readyState) recording.currentTime = segments[index].start;
  byId("playing-from").textContent = "录音定位到 " + formatTime(segments[index].start);
}

recording.addEventListener("loadedmetadata", () => {
  if (selectedSegment !== undefined) recording.currentTime = segments[selectedSegment].start;
});

function selectView(view) {
  for (const button of viewButtons) {
    const selected = button.dataset.view === view;
    button.setAttribute("aria-pressed", String(selected));
    byId(button.dataset.view).hidden = !selected;
  }
  evidence.hidden = true;
}

function quoteRow(index, transcript = false) {
  const segment = segments[index];
  const row = document.createElement("li");
  const stamp = document.createElement(transcript ? "button" : "time");
  stamp.textContent = formatTime(segment.start);
  if (transcript) {
    row.id = "segment-" + index;
    row.tabIndex = -1;
    stamp.type = "button";
    stamp.className = "cite";
    stamp.addEventListener("click", () => seek(index));
  }
  const speaker = document.createElement("span");
  speaker.className = "speaker";
  speaker.textContent = segment.speaker;
  const quote = document.createElement("p");
  quote.className = "quote";
  quote.lang = "en";
  quote.textContent = segment.text;
  const translation = document.createElement("p");
  translation.className = "translation";
  translation.textContent = segment.translation;
  row.append(stamp, speaker, quote, translation);
  return row;
}

function citations(references) {
  return references.map((index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "cite";
    button.textContent = formatTime(segments[index].start);
    button.setAttribute("aria-label", "查看 " + button.textContent + " 的原文出处");
    button.addEventListener("click", () => {
      evidenceTrigger = button;
      seek(index);
      byId("quotes").replaceChildren(quoteRow(index));
      evidence.hidden = false;
      byId("close-evidence").focus({ preventScroll: true });
      evidence.scrollIntoView({ block: "nearest" });
    });
    return button;
  });
}

for (const tab of viewButtons) {
  tab.addEventListener("click", () => selectView(tab.dataset.view));
}

byId("close-evidence").addEventListener("click", () => {
  evidence.hidden = true;
  evidenceTrigger?.focus();
});

byId("play-evidence").addEventListener("click", () => {
  seek(selectedSegment);
  recording.play().catch(() => {
    byId("playing-from").textContent = "录音无法播放，请重试。";
  });
});

byId("open-source").addEventListener("click", () => {
  selectView("transcript");
  byId("search").value = "";
  renderTranscript();
  byId("segment-" + selectedSegment)?.focus();
});

function renderTranscript() {
  const search = byId("search").value.trim().toLowerCase();
  const matches = segments.flatMap((segment, index) => {
    const text = [segment.speaker, segment.text, segment.translation].join(" ").toLowerCase();
    return text.includes(search) ? [quoteRow(index, true)] : [];
  });
  byId("source-list").replaceChildren(...matches);
  byId("empty").hidden = matches.length > 0;
}

function renderCase() {
  for (const [title, notes] of noteGroups) {
    const heading = document.createElement("h3");
    heading.textContent = title;
    const list = document.createElement("ul");
    list.className = "rows";
    for (const [summary, references] of notes) {
      const row = document.createElement("li");
      const links = document.createElement("div");
      links.append(...citations(references));
      row.append(summary, links);
      list.append(row);
    }
    byId("notes-groups").append(heading, list);
  }

  for (const [question, summary, references] of questions) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = question;
    button.setAttribute("aria-pressed", "false");
    byId("presets").append(button);
    button.addEventListener("click", () => {
      for (const preset of byId("presets").children) preset.setAttribute("aria-pressed", String(preset === button));
      evidence.hidden = true;
      const answer = byId("answer");
      const links = document.createElement("div");
      links.append(...citations(references));
      answer.replaceChildren(summary, links);
      answer.hidden = false;
    });
  }

  byId("search").addEventListener("input", renderTranscript);
  renderTranscript();
}

fetch("demo-transcript.json")
  .then((response) => {
    if (!response.ok) throw new Error("Demo transcript unavailable");
    return response.json();
  })
  .then((data) => {
    segments = data;
    renderCase();
  })
  .catch(() => {
    byId("load-error").hidden = false;
  });
