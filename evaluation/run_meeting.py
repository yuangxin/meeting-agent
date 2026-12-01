"""Measure media-to-notes and score an independently reviewed meeting rubric."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

import demo
from compare_retrieval import read_segments


def seconds(start, end):
    if start and end:
        return round((datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds(), 3)
    return None


def measure(media, speakers):
    with TemporaryDirectory(prefix="meeting-flow-eval-") as directory:
        with patch.object(demo, "HISTORY_ROOT", Path(directory)), TestClient(demo.app) as client:
            with media.open("rb") as stream:
                start = perf_counter()
                upload = client.post("/api/transcriptions", headers={"Content-Type": "application/octet-stream"},
                                     params={"filename": media.name, "speakers": speakers,
                                             "auto_analyze": "true"} if speakers else
                                     {"filename": media.name, "auto_analyze": "true"},
                                     content=iter(lambda: stream.read(256 * 1024), b""))
            upload.raise_for_status()
            status = client.get(f"/api/transcriptions/{upload.json()['id']}")
            status.raise_for_status()
            return status.json(), round(perf_counter() - start, 3)


def review_summary(report):
    checks = report["checks"]
    choices = {"pass", "fail", "pending"}
    if any(item["result"] not in choices for item in checks):
        raise ValueError("Each check result must be pass, fail, or pending.")
    evaluated = [item for item in checks if item["result"] != "pending"]
    passed = [item for item in evaluated if item["result"] == "pass"]
    by_field = {}
    for field in sorted({item["field"] for item in checks}):
        group = [item for item in checks if item["field"] == field]
        by_field[field] = {"passed": sum(item["result"] == "pass" for item in group), "total": len(group)}
    return {"passed": len(passed), "total": len(checks), "pending": len(checks) - len(evaluated),
            "blockers": [item["id"] for item in evaluated if item.get("blocking") and item["result"] == "fail"],
            "by_field": by_field}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--media", type=Path)
    source.add_argument("--record-id")
    source.add_argument("--transcript", type=Path, help="Run notes from a fixed, timestamped reference transcript")
    source.add_argument("--review", type=Path, help="Summarize a report after filling in its review results")
    parser.add_argument("--rubric", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--speakers", type=int)
    args = parser.parse_args()
    if args.review:
        report = json.loads(args.review.read_text(encoding="utf-8"))
        summary = review_summary(report)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        if summary["pending"] or summary["blockers"]:
            raise SystemExit(1)
        return
    if not args.rubric or not args.output:
        parser.error("--rubric and --output are required when measuring a meeting")
    rubric = json.loads(args.rubric.read_text(encoding="utf-8"))
    if args.media:
        job, observed = measure(args.media, args.speakers)
    elif args.transcript:
        segments = read_segments(args.transcript)
        start = perf_counter()
        notes = demo.run_deepseek(lambda model: model.summarize(segments))
        observed = round(perf_counter() - start, 3)
        job = {"filename": args.transcript.name, "status": "complete", "analysis_status": "complete",
               "result": {"segments": segments}, "analysis": notes}
    else:
        job, observed = demo.require_job(args.record_id), None
    notes = job.get("edited_analysis") or job.get("analysis") or {}
    segments = job.get("result", {}).get("segments", [])
    cited_ids = {identifier for value in notes.values() if isinstance(value, list)
                 for entry in value for identifier in entry.get("evidence_ids", [])}
    corrections = job.get("source_corrections", {})
    report = {
        "sample": rubric["sample"], "file": job.get("filename"), "reference": rubric.get("reference"),
        "transcription_status": job["status"], "analysis_status": job.get("analysis_status"),
        "asr_error": job.get("message"), "analysis_error": job.get("analysis_message"),
        "timing": {
            "upload_to_notes_seconds": seconds(job.get("upload_started_at"), job.get("notes_saved_at")),
            "upload_seconds": seconds(job.get("upload_started_at"), job.get("created_at")),
            "transcription_seconds": seconds(job.get("created_at"), job.get("transcribed_at")),
            "notes_seconds": observed if args.transcript else seconds(job.get("transcribed_at"), job.get("notes_saved_at")),
            "test_client_seconds": observed if args.media else None,
        },
        "segment_count": len(segments),
        "speaker_count": len({row["speaker"] for row in segments if row.get("speaker") is not None}),
        "notes": notes,
        "cited_segments": [{**row, "text": corrections.get(row["id"], row["text"])}
                           for row in segments if row["id"] in cited_ids],
        "checks": [{**item, "result": "pending", "reviewer_note": ""} for item in rubric["checks"]],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
    print(json.dumps({"report": str(args.output), **report["timing"],
                      "transcription_status": job["status"], "analysis_status": job.get("analysis_status")},
                     ensure_ascii=False, indent=2))
    if report["transcription_status"] != "complete" or report["analysis_status"] != "complete":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
