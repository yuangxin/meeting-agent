const noteGroups = [
  ["财务与业务", [
    ["第四季度总营收 680 亿美元，同比增长 73%。第四季度数据中心营收 620 亿美元，同比增长 75%。", [0, 2]],
    ["全年数据中心营收 1,940 亿美元。游戏业务第四季度同比增长 47%，后续仍面临供应约束。", [1, 4, 5]],
  ]],
  ["产品进度与后续安排", [
    ["首批 Rubin 样品已经交付，管理层计划下半年开始量产出货。", [3]],
    ["黄仁勋计划在 3 月 16 日的 GTC 发表主题演讲。", [12]],
  ]],
  ["下一季度展望", [
    ["营收指引为 780 亿美元，上下浮动 2%。增长预计主要来自数据中心，指引未计入来自中国的数据中心计算收入。", [6, 7, 8, 9]],
  ]],
  ["问答与未决事项", [
    ["管理层将算力供应与 token 产出及客户收入增长联系起来。Rubin 起始爬坡规模仍待明确。", [10, 11]],
  ]],
];

const questions = [
  ["第四季度营收和数据中心业务表现如何？", "公司第四季度总营收 680 亿美元，同比增长 73%。其中数据中心营收 620 亿美元，同比增长 75%，环比增长 22%。全年数据中心营收达 1,940 亿美元。", [0, 2, 1]],
  ["下一季度营收指引是多少？包含中国收入吗？", "下一季度总营收预计为 780 亿美元，上下浮动 2%。增长预计主要来自数据中心，指引未计入来自中国的数据中心计算收入。", [6, 7, 8, 9]],
  ["Rubin 进展如何？量产规模确定了吗？", "首批 Rubin 样品已经交付客户，管理层当时仍计划在下半年开始量产出货。问答环节称起始爬坡规模尚难确定。", [3, 11]],
  ["游戏业务增长后还有哪些供应问题？", "游戏业务季度营收同比增长 47%，受 Blackwell 需求及供应改善推动。管理层同时预计后续仍面临供应约束。", [4, 5]],
  ["黄仁勋何时在 GTC 演讲？", "会议公布的安排是 3 月 16 日在圣何塞 GTC 发表主题演讲。", [12]],
];

const byId = (id) => document.getElementById(id);
const viewButtons = document.querySelectorAll("[data-view]");
const evidence = byId("evidence");
let segments = [];
let evidenceTrigger;
let selectedSegment;

function formatTime(seconds) {
  const minutes = String(Math.floor(seconds / 60)).padStart(2, "0");
  const remainder = String(Math.floor(seconds % 60)).padStart(2, "0");
  return minutes + ":" + remainder;
}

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
  const stamp = document.createElement("time");
  stamp.textContent = formatTime(segment.start);
  if (transcript) {
    row.id = "segment-" + index;
    row.tabIndex = -1;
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
  row.append(stamp, speaker);
  if (segment.text) row.append(quote);
  row.append(translation);
  return row;
}

function citations(references) {
  return references.map((index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "cite";
    button.textContent = formatTime(segments[index].start);
    button.setAttribute("aria-label", "查看 " + button.textContent + " 的引用出处");
    button.addEventListener("click", () => {
      evidenceTrigger = button;
      selectedSegment = index;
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
