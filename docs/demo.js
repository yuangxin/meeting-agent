const byId = (id) => document.getElementById(id);
const viewButtons = document.querySelectorAll("[data-view]");
const evidence = byId("evidence");
let segments = [];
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
  evidence.close();
  byId("contents").hidden = view !== "notes";
  window.scrollTo(0, 0);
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
  speaker.textContent = segment.speaker || "";
  const quote = document.createElement("p");
  quote.className = "quote";
  quote.lang = "en";
  quote.textContent = segment.text;
  const translation = document.createElement("p");
  translation.className = "translation";
  translation.textContent = segment.translation;
  row.append(stamp, speaker);
  if (segment.text) row.append(quote);
  if (segment.translation) row.append(translation);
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
      selectedSegment = index;
      byId("quotes").replaceChildren(quoteRow(index));
      evidence.showModal();
    });
    return button;
  });
}

for (const tab of viewButtons) {
  tab.addEventListener("click", () => selectView(tab.dataset.view));
}

byId("close-evidence").addEventListener("click", () => {
  evidence.close();
});

byId("open-source").addEventListener("click", () => {
  selectView("transcript");
  byId("search").value = "";
  renderTranscript();
  const row = byId("segment-" + selectedSegment);
  row.focus();
  row.scrollIntoView({ block: "center" });
});

function renderTranscript() {
  const search = byId("search").value.trim().toLowerCase();
  const matches = segments.flatMap((segment, index) => {
    const text = [formatTime(segment.start), segment.speaker, segment.text, segment.translation].join(" ").toLowerCase();
    return text.includes(search) ? [quoteRow(index, true)] : [];
  });
  byId("source-list").replaceChildren(...matches);
  byId("count").textContent = matches.length + " / " + segments.length + " 段";
  byId("empty").hidden = matches.length > 0;
}

function renderCase(data) {
  segments = data.segments;
  byId("summary").textContent = data.summary;
  for (const [index, group] of data.groups.entries()) {
    const heading = document.createElement("h3");
    heading.id = "group-" + index;
    heading.textContent = group.title;
    const link = document.createElement("a");
    link.href = "#" + heading.id;
    link.textContent = group.title + " · " + group.items.length;
    byId("contents").append(link);
    const list = document.createElement("ul");
    list.className = "rows";
    for (const item of group.items) {
      const row = document.createElement("li");
      if (item.title || item.detail) {
        const title = document.createElement("strong");
        title.textContent = item.title || item.detail;
        row.append(title);
      }
      const links = document.createElement("div");
      links.append(...citations(item.refs));
      row.append(item.text, links);
      list.append(row);
    }
    byId("notes-groups").append(heading, list);
  }

  for (const [question, answer, refs] of data.questions) {
    const entry = document.createElement("details");
    const title = document.createElement("summary");
    title.textContent = question;
    const body = document.createElement("p");
    body.textContent = answer;
    entry.append(title, body, ...citations(refs));
    byId("presets").append(entry);
  }
  byId("search").addEventListener("input", renderTranscript);
  renderTranscript();
  if (location.hash) byId(location.hash.slice(1))?.scrollIntoView();
}

fetch("demo-transcript.json?v=563")
  .then((response) => {
    if (!response.ok) throw new Error("Demo data unavailable");
    return response.json();
  })
  .then(renderCase)
  .catch(() => {
    byId("summary").hidden = true;
    byId("load-error").hidden = false;
  });
