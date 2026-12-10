"""Build the public NVIDIA report from complete local runs. No API calls."""
from pathlib import Path
from statistics import mean
from nv_context_f1 import scoring_stamp, read


def three(values):
    if len(values) != 3 or any(not 0 <= x <= 1 for x in values):
        raise ValueError("Expected three valid scores")
    return mean(values)


def build(root=Path("output")):
    cases = read("evaluation/bench-nv.json")["cases"]
    refs = read("evaluation/nv-references.json")
    qa = read(root / "b-nv.json")
    answers = qa["results"]
    ranks = read(root / "rank-nv.json")
    notes = read(root / "notes-nv.json")["rounds"]
    calibrated = read(root / "nv-context-f1.json")
    stamp = scoring_stamp(refs, cases, qa["judge"]["model"], answers)
    if calibrated["stamp"] != stamp:
        raise ValueError("Answers, judge or labels changed. Re-run contextual F1.")
    rows, refusals = [], []
    lines = ["# 英伟达 FY2026 Q4 逐题结果", "",
             "[评分方法](../EVALUATION.md) · [问题与证据](bench-nv.json) · [F1 参考答案](nv-references.json)", "",
             "nv1–15 为原题，nv16–30 为新增题。每题使用同一份产品回答。F1 三列为独立评分，均分按未展示舍入前的数值计算。", "",
             "|题号|主题|Recall@10|MRR@10|F1 ①|F1 ②|F1 ③|平均 F1|忠实度|引用准确率|",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    titles = "季度营收 年度数据中心收入 数据中心增速 网络业务 H200对华销售 营收指引 运营费用 回购优先级 库存与现金流 Anthropic与物理AI 会计口径与日程 算力与收入 Vera内存 主权AI 专业可视化 工作站显存 汽车业务 游戏供需 毛利率 主权AI地域与前景 网络扩展 太空计算 实时生成 电力约束 老款GPU 模型生态".split()
    for case in cases:
        k = case["id"]
        answer = answers[k]
        reviews = answer["reviews"]
        if not answer["corpus_isolation"] or len(reviews) != 3 or any("error" in r for r in reviews):
            raise ValueError(k)
        if not case["time_windows"]:
            refusals.append(three([r["unanswerable_correct"] for r in reviews]) > .5)
            continue
        runs = calibrated["results"][k]["runs"]
        f = [runs[str(i)]["score"] for i in range(3)]
        row = [ranks[k]["recall_at_10"], ranks[k]["mrr_at_10"], three(f),
               three([r["faithfulness"] for r in reviews]),
               three([r["citation_precision"] for r in reviews])]
        values = [*row[:2], *f, *row[2:]]
        lines.append("|"+k+"|"+titles[len(rows)]+"|"+"|".join(f"{v:.4f}" for v in values)+"|")
        rows.append(row)
    if len(rows) != 26 or len(refusals) != 4:
        raise ValueError("Incomplete NVIDIA dataset")
    scores = list(map(mean, zip(*rows))) + [three([r["scores"][i] for r in notes]) for i in range(2)]
    labels = ["检索 · Recall@10","检索 · MRR@10","问答 · 事实 F1（校准）","问答 · Faithfulness",
              "引用 · Citation Accuracy","纪要 · Key Point Recall","纪要 · Factual Accuracy"]
    table = ["|指标|原15题|新增15题|全部30题|","|---|---:|---:|---:|"]
    for i,label in enumerate(labels[:5]):
        values=[mean(r[i] for r in group) for group in (rows[:13],rows[13:],rows)]
        cells=[f"{v:.4f}" if i==1 else f"{v:.1%}" for v in values]
        table.append("|"+label+"|"+"|".join(cells)+"|")
    table.append(f"|附项 · 正确拒答|{sum(refusals[:2])}/2|{sum(refusals[2:])}/2|{sum(refusals)}/4|")
    table.extend(["",f"同一份纪要单独评分。要点召回率 {scores[5]:.1%}，事实准确率 {scores[6]:.1%}。"])
    lines += ["", "nv14、nv15、nv29、nv30 为未披露题，按三轮多数票判定。", ""]
    for k,ok in zip(["nv14","nv15","nv29","nv30"],refusals):
        lines.append("- "+k+(" 正确拒答" if ok else " 未正确拒答"))
    lines += ["",
              "## 纪要核验", "", "|轮次|要点召回|有原文支持的事实数 / 抽取事实数|","|---|---:|---:|"]
    for i,r in enumerate(notes,1):
        facts = r["facts"]
        lines.append(f"|{i}|{r['scores'][0]:.1%}|{sum(x['supported'] for x in facts)}/{len(facts)}|")
    (root/"nv-results.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    (root/"nv-scores.md").write_text("\n".join(table)+"\n",encoding="utf8")
    print("\n".join(table))


if __name__ == "__main__":
    build()
