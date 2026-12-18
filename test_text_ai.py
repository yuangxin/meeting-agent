import json
from unittest import TestCase
from unittest.mock import patch

import httpx

from retrieval import (complete_reference_ids, expand_context, fuse_rankings, keyword_rank,
                       position_indices, retrieve_segments)
from text_ai import DeepSeek, NO_EVIDENCE, is_overview_request, text_segments


class TextAITest(TestCase):
    def test_hybrid_search_keeps_duplicate_quotes_at_distinct_times(self):
        segments = [
            {"id": "segment-0001", "text": "周五上线", "start_seconds": 10},
            {"id": "segment-0002", "text": "周五上线", "start_seconds": 900},
        ]
        with patch("retrieval.semantic_rank", return_value=[1]):
            matches = retrieve_segments("上线", segments, "zh")
            self.assertEqual(matches, [segments[1], segments[0]])
        with patch("retrieval.semantic_rank", return_value=[]):
            self.assertEqual(retrieve_segments("上线", segments, "zh"), segments)

    def test_overview_matches_document_requests_without_swallowing_specific_followups(self):
        for question in ("总结一下", "帮我总结全文。", "这个视频主要讲了什么？", "Summarize the transcript",
                         "帮我总结这场会议", "本次电话会的重点是什么？", "Summarize this interview"):
            self.assertTrue(is_overview_request(question), question)
        self.assertFalse(is_overview_request("总结一下第二段的配置要求"))
        self.assertFalse(is_overview_request("总结这场会议里讨论的分工"))

    def test_fusion_rewards_sources_found_by_both_methods(self):
        self.assertEqual(fuse_rankings([0, 2], [1, 2])[0], 2)
        self.assertEqual(fuse_rankings([0, 2], [1, 2], weights=(0.6, 1.0)), [2, 1, 0])
        self.assertEqual(keyword_rank("记忆覆写", ("正常发射", "记忆覆写已完成"), 3), [1])

    def test_questions_can_anchor_the_end_even_when_search_found_earlier_content(self):
        self.assertIn(60, position_indices("接近结尾时什么完成了？", 63))
        self.assertNotIn(9, position_indices("接近结尾时什么完成了？", 63))
        self.assertEqual(position_indices("为什么会完成？", 63), set())

    def test_long_summary_combines_batches_and_drops_unknown_citations(self):
        calls = []

        def respond(request):
            body = json.loads(request.content)
            self.assertEqual(body["model"], "deepseek-flash")
            self.assertEqual(body["response_format"], {"type": "json_object"})
            self.assertEqual(body["thinking"], {"type": "disabled"})
            records = json.loads(body["messages"][1]["content"])
            calls.append(records)
            ids = [records[0]["id"]] if "id" in records[0] else [
                batch["points"][0]["evidence_ids"][0] for batch in records
            ]
            output = {
                "summary": "分批概览",
                "points": [{"text": f"要点 {identifier}", "evidence_ids": [identifier]} for identifier in ids],
                "questions": [{"question": "不存在的内容？", "evidence_ids": ["unknown"]}],
            }
            return httpx.Response(200, json={"choices": [{
                "message": {"content": json.dumps(output)}, "finish_reason": "stop",
            }]})

        paragraphs = ["{}".format(i) + "原文" * 330 for i in range(20)]
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            result = DeepSeek(client, "mock").summarize(text_segments("\n".join(paragraphs)))
        self.assertEqual(len(calls), 3)
        self.assertEqual(sum(len(batch) for batch in calls[:2]), 20)
        self.assertEqual(len(result["points"]), 2)
        self.assertEqual(result["questions"], [])

    def test_summary_retries_only_the_failed_stage_for_empty_and_truncated_json(self):
        calls = []
        first_batch = iter([("stop", "   "), ("stop", None)])
        good_batches = 0

        def respond(request):
            nonlocal good_batches
            body = json.loads(request.content)
            records = json.loads(body["messages"][1]["content"])
            tokens = body["max_tokens"]
            calls.append(tokens)
            if "id" in records[0]:
                reason, raw = ("stop", None) if good_batches else next(first_batch)
                if raw is None:
                    good_batches += 1
                item_id = records[0]["id"]
            else:
                reason, raw = ("length", '{"summary":') if tokens == 4600 else ("stop", None)
                item_id = records[-1]["sections"][0]["evidence_ids"][0]
            if raw is None:
                raw = json.dumps({"summary": "会议概览", "sections": [
                    {"text": "内容", "evidence_ids": [item_id]},
                ]})
            return httpx.Response(200, json={"choices": [{"finish_reason": reason, "message": {"content": raw}}]})

        segments = text_segments("\n".join(str(i) + "录" * 640 for i in range(20)))
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            result = DeepSeek(client, "mock").summarize(segments)
        self.assertEqual(calls, [4200, 4200, 4200, 4600, 6900])
        self.assertEqual(result["sections"][0]["evidence_ids"], ["segment-0018"])

    def test_meeting_fields_drop_unverified_items_and_keep_missing_due_date(self):
        result = DeepSeek.verify_summary({
            "summary": "结账页发布例会。",
            "decisions": [
                {"text": "周五发布", "evidence_ids": ["invalid", "final"]},
                {"text": "周四上线提案取消。", "evidence_ids": ["change"]},
                {"text": "免费版的问题未解决，留待下次讨论。", "evidence_ids": ["open"]},
            ],
            "action_items": [
                {"text": "更新帮助页", "owner": " Alex ", "evidence_ids": ["task"]},
                {"text": "无出处的待办", "evidence_ids": ["invalid"]},
            ],
            "open_issues": [{"text": "首版是否覆盖免费版", "evidence_ids": ["open"]}],
        }, {"change", "final", "task", "open"})
        self.assertEqual(result["decisions"], [{"text": "周五发布", "evidence_ids": ["final"]}])
        self.assertEqual(result["action_items"], [
            {"text": "更新帮助页", "owner": "Alex", "due": None, "evidence_ids": ["task"]},
        ])
        self.assertEqual(result["open_issues"][0]["evidence_ids"], ["open"])

    def test_short_transcript_reaches_model_even_without_keyword_overlap(self):
        calls = []

        def respond(request):
            payload = json.loads(json.loads(request.content)["messages"][1]["content"])
            calls.append(payload)
            self.assertEqual([row["id"] for row in payload["evidence"]], ["segment-0001", "segment-0002"])
            answer = {"answer": "安排在周三", "evidence_ids": [
                "segment-0002" if "release" in payload["question"] else "segment-9999"
            ]}
            return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(answer)}}]})

        segments = text_segments("第一段：天气晴朗。\n第二段：灰度发布安排周三。")
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            model = DeepSeek(client, "mock")
            self.assertEqual(model.answer("When is the release?", segments)["evidence_ids"], ["segment-0002"])
            self.assertEqual(model.answer("astronomy?", segments), NO_EVIDENCE)
        self.assertEqual(len(calls), 2)

    def test_hybrid_question_translates_and_includes_adjacent_segments(self):
        calls = []

        def respond(request):
            payload = json.loads(json.loads(request.content)["messages"][1]["content"])
            calls.append(payload)
            if len(calls) == 1:
                self.assertNotIn("evidence", payload)
                output = {"terms": "What was the release date?"}
            else:
                ids = [row["id"] for row in payload["evidence"]]
                self.assertEqual(ids, ["segment-0005", "segment-0006", "segment-0007"])
                output = {"answer": "周三。", "evidence_ids": ["segment-0006"]}
            return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(output)}}]})

        segments = text_segments("\n".join(f"English paragraph {i}" for i in range(12)))
        with httpx.Client(transport=httpx.MockTransport(respond)) as client, patch(
            "text_ai.retrieve_segments", return_value=[segments[5]],
        ) as retrieve:
            result = DeepSeek(client, "mock").answer("发布日期是什么时候？", segments)
        retrieve.assert_called_once_with("What was the release date?", segments, "en")
        self.assertEqual(result["evidence_ids"], ["segment-0006"])

    def test_reference_context_does_not_join_two_meetings(self):
        segments = [
            {"id": "m1-segment-0001", "text": "First recording."},
            {"id": "m2-segment-0001", "text": "The ISM is the next item."},
            {"id": "m2-segment-0002", "text": "It is diffuse."},
        ]
        self.assertEqual(expand_context(segments, [2], wider=True), [1, 2])
        self.assertEqual(complete_reference_ids(segments, ["m2-segment-0002"]),
                         ["m2-segment-0001", "m2-segment-0002"])

    def test_partial_answer_expands_long_meeting_once_and_traces_final_context(self):
        segments = [{"id": f"segment-{i:04d}", "text": f"Discussion {i}. " + "Details " * 46}
                    for i in range(60)]
        model = DeepSeek(None, None)
        trace = {}
        responses = [
            {"answer": "Only half is resolved.", "evidence_ids": [segments[0]["id"]], "needs_more_evidence": True},
            {"answer": "Both details.", "evidence_ids": [segments[0]["id"], segments[10]["id"]]},
        ]
        with patch("text_ai.layered_rank", side_effect=[[0], [0, 10]]) as rank, patch.object(
            model, "answer_from_evidence", side_effect=responses,
        ) as answer:
            result = model.answer("How did the discussion conclude?", segments, trace=trace)
        self.assertEqual((rank.call_count, answer.call_count), (2, 2))
        self.assertTrue(trace["expanded"])
        self.assertIn(segments[10]["id"], trace["context_ids"])
        self.assertEqual(result, responses[1])

    def test_long_notes_audit_can_keep_a_decision_dropped_by_the_merge(self):
        segments = [{"id": f"segment-{i:04d}", "text": "English transcript " * 37,
                     "start_seconds": 30 * i, "end_seconds": 30 * i + 29} for i in range(45)]
        segments[-2]["text"] = "The next term is ISM."
        segments[-1]["text"] = "It is diffuse, so leave it out."
        calls = []

        def stage(name, instruction, content, valid_ids, **kwargs):
            calls.append((name, content))
            raw = {"summary": "会议记录"}
            if name == "复查长会议末段":
                raw["decisions"] = [{"text": "ISM 不列为源类型。", "evidence_ids": [segments[-1]["id"]]}]
            return DeepSeek.verify_summary(raw, valid_ids, final=kwargs["final"])

        model = DeepSeek(None, None)
        with patch.object(model, "summarize_stage", side_effect=stage):
            result = model.summarize(segments)
        self.assertEqual([name for name, _ in calls[-2:]], ["汇总长音频纪要", "复查长会议末段"])
        self.assertEqual(result["decisions"][0]["evidence_ids"], [row["id"] for row in segments[-2:]])
