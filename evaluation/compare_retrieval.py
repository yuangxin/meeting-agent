"""Compare retrieval variants using frozen labels without calling a generator."""

import argparse
from collections import defaultdict
from html import unescape
import json
from math import log2
from pathlib import Path
import re
from statistics import mean, median
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from retrieval import language, position_indices, retrieve_segments, semantic_rank
from text_ai import DeepSeek


def evidence_groups(case, segments, *, transcript_id=None):
    mapped = case.get("asr_evidence", {}).get(transcript_id)
    if mapped is not None:
        return [set(group) for group in mapped]
    if "time_windows" in case:
        groups = []
        for windows in case["time_windows"]:
            alternatives = windows if isinstance(windows[0], list) else [windows]
            groups.append({
                s["id"] for s in segments if s.get("start_seconds") is not None and
                s.get("end_seconds") is not None and any(
                    s["start_seconds"] < end and s["end_seconds"] > start for start, end in alternatives)
            })
        return groups
    return [{f"segment-{i:04d}" for i in group} for group in case["evidence"]]


def measure(groups, ranked, context):
    hits = [bool(set(context) & group) for group in groups]
    metrics = {"coverage": mean(hits), "all_evidence": all(hits)}
    relevant = set().union(*groups)
    ranked = list(dict.fromkeys(ranked))
    for k in (5, 10):
        gains = [rank for rank, key in enumerate(ranked[:k], 1) if key in relevant]
        ideal = sum(1 / log2(rank + 1) for rank in range(1, min(k, len(relevant)) + 1))
        metrics.update({
            f"recall_at_{k}": len(gains) / len(relevant) if relevant else 0.0,
            f"mrr_at_{k}": 1 / gains[0] if gains else 0.0,
            f"ndcg_at_{k}": sum(1 / log2(rank + 1) for rank in gains) / ideal if ideal else 0.0,
            f"group_recall_at_{k}": mean(bool(set(ranked[:k]) & group) for group in groups),
        })
    return metrics


def read_segments(path):
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".srt":
        captions = []
        for block in re.split(r"\n\s*\n", raw):
            lines = block.splitlines()
            if len(lines) >= 3 and " --> " in lines[1]:
                start, end = lines[1].split(" --> ", 1)
                captions.append((srt_seconds(start), srt_seconds(end), "", unescape(" ".join(lines[2:]))))
        return merge_timed(captions)
    payload = json.loads(raw)
    if isinstance(payload, list):
        return merge_timed(payload) if payload and isinstance(payload[0], list) else payload
    corrections = payload.get("source_corrections", {})
    result = payload.get("result", payload)
    return [{**s, "text": corrections.get(s["id"], s["text"])} for s in result["segments"]]


def srt_seconds(value):
    h, m, s = map(float, value.strip().replace(",", ".").split(":"))
    return 3600 * h + 60 * m + s


def merge_timed(rows):
    speakers = defaultdict(list)
    for start, end, speaker, text in rows:
        speakers[speaker].append((start, end, text))
    chunks = []
    for speaker, entries in speakers.items():
        group = []
        for start, end, text in entries:
            if group and (start - group[0][0] >= 10 or start - group[-1][1] > 3):
                chunks.append((group[0][0], group[-1][1], speaker, " ".join(item[2] for item in group)))
                group = []
            group.append((start, end, text))
        if group:
            chunks.append((group[0][0], group[-1][1], speaker, " ".join(item[2] for item in group)))
    return [{"id": f"segment-{i:04d}", "start_seconds": start, "end_seconds": end, "text": text,
             **({"speaker": speaker} if speaker else {})}
            for i, (start, end, speaker, text) in enumerate(sorted(chunks), 1)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dataset", type=Path)
    p.add_argument("--record-id")
    p.add_argument("--transcript", type=Path, help="A transcript snapshot or array of timestamped segments")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    data = json.loads(args.dataset.read_text(encoding="utf-8"))
    if args.transcript and any("time_windows" not in row for row in data["cases"]):
        p.error("Use time_windows labels when comparing a different transcript")
    record_id = args.record_id or data.get("record_id")
    if not args.transcript and not record_id:
        p.error("Supply --record-id or --transcript")
    source = args.transcript or ROOT / "output" / "history" / record_id / "record.json"
    segments = read_segments(source)
    locale = language(" ".join(s["text"] for s in segments)) or "en"
    model = DeepSeek(None, None)
    positions = {s["id"]: i for i, s in enumerate(segments)}
    texts = tuple(item["text"] for item in segments)
    variants = ("semantic_only", "legacy", "layered", "layered_rerank", "routed")
    rows = {name: [] for name in variants}
    excluded = []
    skipped = defaultdict(int)
    for case in data["cases"]:
        groups = evidence_groups(case, segments, transcript_id=None if args.transcript else record_id)
        if not groups:
            excluded.append(case["id"])
            continue
        question = case.get("retrieval_query", case["question"])
        if language(question) not in (None, locale):
            p.error(f"Use a retrieval_query in the transcript language for {case['id']}")
        for variant in variants:
            start = perf_counter()
            if variant == "semantic_only":
                ranked = [segments[i]["id"] for i in semantic_rank(question, texts, locale, 10)]
                if not ranked:
                    skipped[variant] += 1
                    continue
                context = ranked
            elif variant == "legacy":
                ranked = [item["id"] for item in retrieve_segments(question, segments, locale)]
                seeds = {positions[key] for key in ranked} | position_indices(question, len(segments))
                if not seeds:
                    seeds = {round(i * (len(segments) - 1) / 5) for i in range(6)}
                context = [segments[i]["id"] for i in sorted({
                    j for i in seeds for j in range(max(0, i - 1), min(len(segments), i + 2))
                })]
            else:
                trace = {}
                selected, _, _ = model.select_evidence(question, segments, trace=trace,
                                                       rerank=variant.endswith("rerank"), probe=variant == "routed")
                if variant.endswith("rerank") and not trace.get("rerank_applied"):
                    skipped[variant] += 1
                    continue
                ranked = trace.get("ranked_ids", [])
                context = [item["id"] for item in selected]
            rows[variant].append({"case": case["id"], "ranked_ids": ranked, "context_ids": context,
                                  "seconds": perf_counter() - start, **measure(groups, ranked, context)})
    summary = {}
    for name, results in rows.items():
        keys = ["coverage", "all_evidence", *(f"{metric}_at_{k}" for k in (5, 10)
                for metric in ("recall", "mrr", "ndcg", "group_recall"))]
        summary[name] = {key: mean(row[key] for row in results) if results else None for key in keys} | {
            "cases": len(results), "skipped": skipped[name],
            "median_seconds": median(row["seconds"] for row in results) if results else None,
            "mean_context_segments": mean(len(row["context_ids"]) for row in results) if results else None,
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump({"dataset": args.dataset.name, "transcript": source.name, "segments": len(segments),
                   "unanswerable_excluded": excluded, "summary": summary, "rows": rows},
                  stream, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
