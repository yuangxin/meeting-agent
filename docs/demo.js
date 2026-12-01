const segments = {
  quarter: ["02:14.5", "Total revenue of 68 billion was up 73% year over year accelerating from Q3."],
  year: ["03:12.8", "On a full year basis data center generated revenue of 194 billion up 68% year over year."],
  forecast: ["18:40.4", "Total revenue is expected to be 78 billion."],
  range: ["18:44.6", "Plus or minus 2%."],
  growth: ["18:46.7", "We expect most of our growth to be driven by data center consistent with last quarter."],
  china: ["18:52.0", "We are not assuming any data center compute revenue from China in our outlook."],
};

const items = [
  {
    summary: "第四季度总营收为 680 亿美元，同比增长 73%。",
    question: "第四季度营收是多少？",
    references: ["quarter"],
  },
  {
    summary: "全年数据中心业务营收为 1,940 亿美元，同比增长 68%。",
    question: "全年数据中心业务表现如何？",
    references: ["year"],
  },
  {
    summary: "下一季度营收指引为 780 亿美元，上下浮动 2%。指引未计入来自中国的数据中心计算收入。",
    question: "下一季度指引是多少？是否计入中国收入？",
    references: ["forecast", "range", "china"],
  },
];

const byId = (id) => document.getElementById(id);
const viewButtons = document.querySelectorAll("[data-view]");
const evidence = byId("evidence");
let evidenceTrigger;

function quoteRow(id) {
  const [time, quote] = segments[id];
  const row = document.createElement("li");
  const stamp = document.createElement("time");
  stamp.textContent = time;
  row.append(stamp, quote);
  return row;
}

function citations(references) {
  return references.map((id) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "cite";
    button.textContent = segments[id][0];
    button.setAttribute("aria-label", `查看 ${button.textContent} 的原文出处`);
    button.addEventListener("click", () => {
      evidenceTrigger = button;
      const adjacent = id === "forecast" || id === "range" ? ["forecast", "range"] : [id];
      byId("quotes").replaceChildren(...adjacent.map(quoteRow));
      evidence.hidden = false;
      byId("close-evidence").focus({ preventScroll: true });
      evidence.scrollIntoView({ block: "nearest" });
    });
    return button;
  });
}

for (const tab of viewButtons) {
  tab.addEventListener("click", () => {
    for (const button of viewButtons) {
      const selected = button === tab;
      button.setAttribute("aria-pressed", String(selected));
      byId(button.dataset.view).hidden = !selected;
    }
    evidence.hidden = true;
  });
}

byId("close-evidence").addEventListener("click", () => {
  evidence.hidden = true;
  evidenceTrigger?.focus();
});

function renderTranscript() {
  const search = byId("search").value.trim().toLowerCase();
  const matches = Object.keys(segments).filter((id) => segments[id].join(" ").toLowerCase().includes(search));
  byId("source-list").replaceChildren(...matches.map(quoteRow));
  byId("empty").hidden = matches.length > 0;
}

byId("search").addEventListener("input", renderTranscript);
renderTranscript();

for (const item of items) {
  const point = document.createElement("li");
  const references = document.createElement("div");
  references.append(...citations(item.references));
  point.append(item.summary, references);
  byId("highlights").append(point);

  const question = document.createElement("button");
  question.type = "button";
  question.textContent = item.question;
  question.setAttribute("aria-pressed", "false");
  byId("presets").append(question);
  question.addEventListener("click", () => {
    for (const button of byId("presets").children) button.setAttribute("aria-pressed", String(button === question));
    evidence.hidden = true;
    const answer = byId("answer");
    const references = document.createElement("div");
    references.append(...citations(item.references));
    answer.replaceChildren(item.summary, references);
    answer.hidden = false;
  });
}
