"""Compare retrieval variants using frozen labels with optional NVIDIA QA."""

import argparse
import asyncio
from contextlib import AsyncExitStack
import hashlib
import os
from collections import defaultdict
from html import unescape
import json
from math import log2
from pathlib import Path
import re
from statistics import mean, median
import sys
from time import perf_counter, sleep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from retrieval import language, position_indices, retrieve_segments, semantic_rank
from text_ai import DeepSeek, IncompleteModelOutput, MODEL
from retrieval import EN_MODEL, fuse_rankings, keyword_rank, semantic_model
import httpx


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


def coverage(groups, ids):
    present = set(ids)
    return mean(bool(group & present) for group in groups) if groups else None


def measure(groups, ranked, context):
    """Recall counts unique segments. Group recall counts groups hit at least once."""
    context_score = coverage(groups, context)
    metrics = {"coverage": context_score, "all_evidence": context_score == 1 if groups else None}
    relevant = set().union(*groups)
    ranked = list(dict.fromkeys(ranked))
    for k in (5, 10):
        gains = [rank for rank, key in enumerate(ranked[:k], 1) if key in relevant]
        ideal = sum(1 / log2(rank + 1) for rank in range(1, min(k, len(relevant)) + 1))
        metrics.update({
            f"recall_at_{k}": len(gains) / len(relevant) if relevant else 0.0,
            f"mrr_at_{k}": 1 / gains[0] if gains else 0.0,
            f"ndcg_at_{k}": sum(1 / log2(rank + 1) for rank in gains) / ideal if ideal else 0.0,
            f"group_recall_at_{k}": coverage(groups, ranked[:k]),
        })
    metrics["all_evidence_at_10"] = metrics["group_recall_at_10"] == 1
    return metrics if groups else dict.fromkeys(metrics)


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


DATASET = Path(__file__).with_name("nvidia-fy2026-q4.json")

K = 10
RRF_WEIGHTS = (0.6, 1.0)
BASELINES = ("bm25", "vector", "hybrid")
WEIGHTED = "hybrid-weighted"
EXPANDED = "hybrid-expanded"
METHODS = (*BASELINES, WEIGHTED, EXPANDED)


def save(report, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    temporary.replace(output)


def build_rows(cases, source, methods):
    texts = tuple(row["text"] for row in source)
    rows = {}
    for case in cases:
        question = case["question"]
        bm25 = keyword_rank(question, texts, K * 2)
        vector = semantic_rank(question, texts, "en", K * 2)
        rankings = {
            "bm25": bm25[:K], "vector": vector[:K], "hybrid": fuse_rankings(bm25, vector, limit=K),
            WEIGHTED: fuse_rankings(bm25, vector, limit=K, weights=RRF_WEIGHTS),
            EXPANDED: fuse_rankings(bm25, vector, limit=K),
        }
        for method in methods:
            ranking = rankings[method]
            radius = 2 if method == EXPANDED else 1
            nearby = sorted({j for i in ranking for j in range(max(0, i - radius), min(len(source), i + radius + 1))})
            rows[f"{method}/{case['id']}"] = {
                "case": case["id"], "method": method,
                "ranked_ids": [source[i]["id"] for i in ranking],
                "context_ids": [source[i]["id"] for i in nearby],
            }
    return rows


def answer(model, case, context):
    for attempt in range(2):
        try:
            return model.answer_from_evidence(case["question"], context, False)
        except (httpx.TransportError, IncompleteModelOutput):
            if attempt:
                raise
        except httpx.HTTPStatusError as error:
            if attempt or error.response.status_code not in {429, 500, 502, 503, 504}:
                raise
            sleep(2)


def score_nvidia_row(case, row):
    scores = measure(evidence_groups(case, ()), row["ranked_ids"], row["context_ids"])
    row["context_coverage"] = scores.pop("coverage")
    row.update(scores)


async def run_nvidia(output, qa):
    import torch
    from importlib.metadata import version
    start = perf_counter()
    dataset_bytes = DATASET.read_bytes()
    dataset = json.loads(dataset_bytes)
    record = ROOT / "output" / "history" / dataset["record_id"] / "record.json"
    job = json.loads(record.read_text(encoding="utf-8"))
    source = job["result"]["segments"]
    segments = {row["id"]: row for row in source}
    cases = {case["id"]: case for case in dataset["cases"]}
    for case in cases.values():
        for group in case["evidence"]:
            assert all(f"segment-{number:04d}" in segments for number in group)
    checksum = hashlib.sha256(dataset_bytes + json.dumps(source, ensure_ascii=False).encode()).hexdigest()
    torch.set_num_threads(min(4, torch.get_num_threads()))
    if semantic_model(EN_MODEL) is None:
        raise RuntimeError("The installed vector model is required to compare the five methods.")
    if output.exists():
        report = json.loads(output.read_text(encoding="utf-8"))
        if report.get("metric_schema") != "segment-v1" or report["benchmark_checksum"] != checksum:
            raise RuntimeError("Incompatible checkpoint. Choose a new --output path.")
    else:
        report = {
            "metric_schema": "segment-v1", "benchmark_checksum": checksum, "transcript_segments": len(source),
            "duration_seconds": job["result"]["duration_seconds"], "ragas_version": version("ragas") if qa else None,
            "generator": MODEL, "judge": MODEL, "embedding_model": EN_MODEL, "k": K,
            "results": {},
        }
    missing = [method for method in METHODS if any(f"{method}/{k}" not in report["results"] for k in cases)]
    if missing:
        for key, row in build_rows(cases.values(), source, missing).items():
            report["results"].setdefault(key, row)
        report["weighted_rrf_weights"] = list(RRF_WEIGHTS)
    rows = report["results"]
    for row in rows.values():
        score_nvidia_row(cases[row["case"]], row)
    save(report, output)
    for method in METHODS:
        measured = [r for r in rows.values() if r["method"] == method and r["recall_at_10"] is not None]
        print(f"{method}: Recall@{K}={mean(r['recall_at_10'] for r in measured):.3f}, "
              f"MRR@{K}={mean(r['mrr_at_10'] for r in measured):.3f}, "
              f"GroupRecall@{K}={mean(r['group_recall_at_10'] for r in measured):.3f}, "
              f"context coverage={mean(r['context_coverage'] for r in measured):.3f} ({len(measured)} questions)",
              flush=True)

    if not qa:
        return
    os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")
    from demo import get_deepseek_key
    from instructor import Mode, from_openai
    from openai import AsyncOpenAI
    from ragas.llms.base import InstructorLLM
    from ragas.metrics.collections import FactualCorrectness, Faithfulness

    report["ragas_version"] = version("ragas")
    key = get_deepseek_key()
    gate = asyncio.Semaphore(8)
    async with AsyncExitStack() as resources:
        judge = await resources.enter_async_context(
            AsyncOpenAI(api_key=key, base_url="https://api.deepseek.com/v1", timeout=70)
        )
        client = resources.enter_context(httpx.Client(timeout=70))
        model = DeepSeek(client, key)
        llm = InstructorLLM(
            client=from_openai(judge, mode=Mode.JSON), model=MODEL, provider="openai",
            max_tokens=2500, extra_body={"thinking": {"type": "disabled"}},
        )
        faithfulness = Faithfulness(llm=llm)
        correctness = FactualCorrectness(llm=llm, mode="f1")

        async def evaluate(row):
            case = cases[row["case"]]
            context = [segments[identifier] for identifier in row["context_ids"]]
            row.pop("error", None)
            async with gate:
                try:
                    if "answer" not in row:
                        row["answer"] = await asyncio.to_thread(answer, model, case, context)
                        save(report, output)
                    supplied = row["answer"]
                    abstained = not supplied["evidence_ids"]
                    if not case["evidence"]:
                        row["abstained"] = abstained
                    elif abstained:
                        row.update(answer_f1=0.0, faithfulness=None)
                    else:
                        if "faithfulness" not in row:
                            score = await faithfulness.ascore(
                                user_input=case["question"], response=supplied["answer"],
                                retrieved_contexts=[segment["text"] for segment in context],
                            )
                            row["faithfulness"] = float(score.value)
                            save(report, output)
                        if "answer_f1" not in row:
                            score = await correctness.ascore(response=supplied["answer"], reference=case["reference"])
                            row["answer_f1"] = float(score.value)
                except Exception as error:
                    row["error"] = type(error).__name__
                save(report, output)
                print(row["method"], row["case"], row.get("answer_f1"), row.get("error", "ok"), flush=True)

        await asyncio.gather(*(evaluate(row) for row in rows.values()
                               if "answer_f1" not in row and "abstained" not in row))

    print(f"Evaluation artifacts: {output}. Elapsed: {perf_counter() - start:.1f}s", flush=True)
    if any("error" in row for row in rows.values()):
        raise SystemExit(1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("dataset", nargs="?", type=Path)
    mode.add_argument("--nvidia", action="store_true", help="Compare five methods on the saved NVIDIA dataset")
    p.add_argument("--qa", action="store_true", help="Run paid NVIDIA generation and grading")
    p.add_argument("--record-id")
    p.add_argument("--transcript", type=Path, help="A transcript snapshot or array of timestamped segments")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    if args.nvidia:
        if args.transcript or args.record_id:
            p.error("--nvidia uses its fixed record")
        return asyncio.run(run_nvidia(args.output, args.qa))
    if args.qa:
        p.error("--qa requires --nvidia")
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
        keys = ["coverage", "all_evidence", "all_evidence_at_10", *(f"{metric}_at_{k}" for k in (5, 10)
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
