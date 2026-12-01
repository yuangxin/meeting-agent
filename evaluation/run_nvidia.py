"""Evaluate retrieval and grounded QA on the saved NVIDIA Q4 FY2026 transcript."""

import asyncio
from contextlib import AsyncExitStack
import hashlib
import json
import os
from pathlib import Path
from statistics import mean
import sys
from time import perf_counter, sleep

os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import httpx
from instructor import Mode, from_openai
from openai import AsyncOpenAI
from ragas import __version__ as ragas_version
from ragas.llms.base import InstructorLLM
from ragas.metrics.collections import FactualCorrectness, Faithfulness
import torch

from demo import get_deepseek_key
from retrieval import EN_MODEL, fuse_rankings, keyword_rank, semantic_model, semantic_rank
from text_ai import DeepSeek, IncompleteModelOutput, MODEL


DATASET = Path(__file__).with_name("nvidia-fy2026-q4.json")
OUTPUT = ROOT / "output" / "evaluation" / "nvidia-fy2026-q4.json"
K = 10
RRF_WEIGHTS = (0.6, 1.0)
BASELINES = ("bm25", "vector", "hybrid")
WEIGHTED = "hybrid-weighted"
EXPANDED = "hybrid-expanded"
METHODS = (*BASELINES, WEIGHTED, EXPANDED)


def expected_groups(case):
    return [{f"segment-{number:04d}" for number in group} for group in case["evidence"]]


def coverage(groups, ids):
    present = set(ids)
    return mean(bool(group & present) for group in groups) if groups else None


def reciprocal_rank(groups, ids):
    if not groups:
        return None
    relevant = set().union(*groups)
    return next((1 / rank for rank, identifier in enumerate(ids, 1) if identifier in relevant), 0.0)


def save(report):
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    temporary.replace(OUTPUT)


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
        evidence = expected_groups(case)
        for method in methods:
            ranking = rankings[method]
            retrieved = {source[i]["id"] for i in ranking}
            recalls = [bool(group & retrieved) for group in evidence]
            radius = 2 if method == EXPANDED else 1
            nearby = sorted({j for i in ranking for j in range(max(0, i - radius), min(len(source), i + radius + 1))})
            rows[f"{method}/{case['id']}"] = {
                "case": case["id"], "method": method,
                "ranked_ids": [source[i]["id"] for i in ranking],
                "context_ids": [source[i]["id"] for i in nearby],
                "recall_at_10": mean(recalls) if recalls else None,
                "all_evidence_at_10": all(recalls) if recalls else None,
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


async def main():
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
        raise RuntimeError("The installed vector model is required to compare the three methods.")
    if OUTPUT.exists():
        report = json.loads(OUTPUT.read_text(encoding="utf-8"))
        if report["benchmark_checksum"] != checksum:
            raise RuntimeError("Existing output is for another benchmark. Move it before rerunning.")
    else:
        report = {
            "benchmark_checksum": checksum, "transcript_segments": len(source),
            "duration_seconds": job["result"]["duration_seconds"], "ragas_version": ragas_version,
            "generator": MODEL, "judge": MODEL, "embedding_model": EN_MODEL, "k": K,
            "results": {},
        }
    first_case = next(iter(cases))
    missing = [method for method in METHODS if f"{method}/{first_case}" not in report["results"]]
    if missing:
        report["results"].update(build_rows(cases.values(), source, missing))
        report["weighted_rrf_weights"] = list(RRF_WEIGHTS)
        save(report)
    rows = report["results"]
    for row in rows.values():
        groups = expected_groups(cases[row["case"]])
        row["mrr_at_10"] = reciprocal_rank(groups, row["ranked_ids"])
        row["context_coverage"] = coverage(groups, row["context_ids"])
    save(report)
    for method in METHODS:
        measured = [r for r in rows.values() if r["method"] == method and r["recall_at_10"] is not None]
        print(f"{method}: Recall@{K}={mean(r['recall_at_10'] for r in measured):.3f}, "
              f"MRR@{K}={mean(r['mrr_at_10'] for r in measured):.3f}, "
              f"context coverage={mean(r['context_coverage'] for r in measured):.3f} ({len(measured)} questions)",
              flush=True)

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
                        save(report)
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
                            save(report)
                        if "answer_f1" not in row:
                            score = await correctness.ascore(response=supplied["answer"], reference=case["reference"])
                            row["answer_f1"] = float(score.value)
                except Exception as error:
                    row["error"] = type(error).__name__
                save(report)
                print(row["method"], row["case"], row.get("answer_f1"), row.get("error", "ok"), flush=True)

        await asyncio.gather(*(evaluate(row) for row in rows.values()
                               if "answer_f1" not in row and "abstained" not in row))

    print(f"Evaluation artifacts: {OUTPUT}. Elapsed: {perf_counter() - start:.1f}s", flush=True)
    if any("error" in row for row in rows.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
