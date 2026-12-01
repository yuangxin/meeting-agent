import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import wave

from fastapi.testclient import TestClient
from imageio_ffmpeg import get_ffmpeg_exe

from demo import CloudAccess, app


class DemoTest(TestCase):
    def setUp(self):
        scratch = self.enterContext(TemporaryDirectory())
        self.enterContext(patch("demo.HISTORY_ROOT", Path(scratch)))

    def test_cloud_mode_protects_application_and_leaves_health_check_available(self):
        password = "test-only-cloud-password"
        with TestClient(CloudAccess(app, password)) as client:
            self.assertEqual(client.get("/healthz").status_code, 204)
            self.assertEqual(client.get("/").status_code, 401)
            self.assertEqual(client.get("/api/history", auth=("meeting", "wrong")).status_code, 401)
            self.assertEqual(client.get("/api/history/" + "a" * 32 + "/media").status_code, 401)
            self.assertEqual(client.get("/api/history", auth=("meeting", password)).status_code, 200)

    def test_meeting_scope_persists_followups_and_keeps_evidence_separate(self):
        from demo import HISTORY_ROOT, update_job, write_job

        ids = ["a" * 32, "b" * 32]
        segment = "segment-0001"
        for index, identifier in enumerate(ids, 1):
            (HISTORY_ROOT / identifier).mkdir()
            write_job(identifier, {
                "filename": f"meeting-{index}.mp3", "title": f"例会 {index}", "status": "complete",
                "created_at": f"2026-11-{index:02d}T00:00:00+00:00",
                "result": {"segments": [{"id": segment, "start_seconds": 2, "end_seconds": 5,
                                         "text": f"第 {index} 场会议的决议"}]},
            })
        with TestClient(app) as client, patch.dict(os.environ, {
            "DEEPSEEK_API_KEY": "mock",
        }), patch("demo.DeepSeek") as factory:
            model = factory.return_value
            model.answer.side_effect = [
                {"answer": "采用方案甲。", "evidence_ids": [segment]},
                {"answer": "由 Maya 负责。", "evidence_ids": [segment]},
            ]
            question_url = f"/api/documents/{ids[0]}/questions"
            first = client.post(question_url, json={"question": "最后采用什么？", "save": True}).json()
            self.assertEqual(first["citations"][0]["record_id"], ids[0])
            client.post(question_url, json={"question": "这个方案谁负责？", "save": True}).raise_for_status()
            model.answer.assert_called_with("这个方案谁负责？", [
                {"id": segment, "start_seconds": 2, "end_seconds": 5, "text": "第 1 场会议的决议"},
            ], [], history=[{"question": "最后采用什么？", "answer": "采用方案甲。"}])
            history = client.get(question_url).json()["turns"]
            self.assertEqual([turn["answer"] for turn in history], ["采用方案甲。", "由 Maya 负责。"])
            self.assertNotIn("question_history", client.get(f"/api/transcriptions/{ids[0]}").json())
            for identifier in ids:
                response = client.patch(f"/api/history/{identifier}/project", json={"name": " 网站   改版 "})
                self.assertEqual(response.json(), {"project": "网站 改版"})
            cross = {"question": "两场分别做了什么决定？", "save": True, "meeting_ids": [ids[1]]}
            comparison_url = f"{question_url}?meeting_ids={ids[1]}"
            self.assertEqual(client.post(question_url, json=cross).status_code, 422)
            self.assertEqual(client.get(comparison_url).status_code, 422)
            self.assertEqual(model.answer.call_count, 2)
            old_turn = {"id": "old-comparison", "question": "两场分别做了什么决定？",
                        "answer": "旧跨场结果", "revisions": {identifier: 0 for identifier in ids}}
            update_job(ids[0], question_history=[*history, old_turn])
            self.assertEqual(client.get(question_url).json()["turns"], history)
            client.put(f"/api/documents/{ids[1]}/segments/{segment}",
                       json={"text": "已校对的第二场会议决议", "revision": 0}).raise_for_status()
            self.assertEqual(client.get(question_url).json()["turns"], history)

    def test_import_transcript_keeps_original_time_offsets(self):
        payload = {"duration_seconds": 5.8, "segments": [
            {"start_seconds": 3, "end_seconds": 5.16, "text": "Second."},
            {"start_seconds": .16, "end_seconds": 2.2, "text": "First."},
        ]}
        with TestClient(app) as client:
            response = client.post("/api/transcripts", json=payload)
            self.assertEqual(response.status_code, 201)
            result = response.json()["result"]
            self.assertEqual(result["source_type"], "transcript")
            self.assertEqual([segment["start_seconds"] for segment in result["segments"]], [.16, 3])
            payload["segments"][0]["end_seconds"] = 20
            self.assertEqual(client.post("/api/transcripts", json=payload).status_code, 400)

    def test_import_text_generate_analysis_and_answer_with_citations(self):
        expected = {
            "summary": "发布分两步。",
            "points": [{"text": "先灰度。", "evidence_ids": ["segment-0001"]}],
            "questions": [{"question": "怎么发布？", "evidence_ids": ["segment-0001"]}],
        }
        with TestClient(app) as client, patch.dict(os.environ, {
            "DEEPSEEK_API_KEY": "mock",
        }), patch("demo.DeepSeek") as factory:
            model = factory.return_value
            model.summarize.return_value = expected
            model.answer.return_value = {"answer": "先灰度。", "evidence_ids": ["segment-0001"]}
            imported = client.post("/api/texts", json={"text": "先灰度发布。\n\n之后再全量。"})
            self.assertEqual(imported.status_code, 201)
            doc = imported.json()
            self.assertEqual(len(doc["result"]["segments"]), 2)
            path = f"/api/documents/{doc['id']}"
            self.assertEqual(client.post(f"{path}/analysis").json(), expected)
            self.assertEqual(client.post(f"{path}/analysis").json(), expected)
            overview = client.post(f"{path}/questions", json={"question": "总结一下"}).json()
            self.assertEqual(overview["kind"], "overview")
            self.assertIn("发布分两步", overview["answer"])
            self.assertEqual(overview["evidence_ids"], ["segment-0001"])
            model.summarize.assert_called_once()
            reply = client.post(f"{path}/questions", json={"question": "怎么发布？"})
            self.assertEqual(reply.json(), model.answer.return_value)
            model.answer.assert_called_once_with("怎么发布？", doc["result"]["segments"], ["segment-0001"])

    def test_browser_upload_runs_audio_only_pipeline(self):
        result = {"segments": [{"id": "segment-0001", "start_seconds": 0.2,
                               "end_seconds": 0.8, "text": "Hello."}]}
        with TestClient(app) as client, patch.dict(os.environ, {
            "DASHSCOPE_WORKSPACE_ID": "ws-demo", "DASHSCOPE_API_KEY": "mock",
        }), patch("demo.extract_audio") as extract, patch("demo.FunASR") as factory:
            provider = factory.return_value

            def audio_only(video, audio):
                self.assertEqual(video.read_bytes(), b"video-fixture")
                audio.write_bytes(b"audio-fixture")

            def upload(audio):
                self.assertEqual(audio.name, "audio.wav")
                self.assertEqual(audio.read_bytes(), b"audio-fixture")
                self.assertTrue(extract.call_args.args[0].exists())
                return "oss://dashscope-instant/test/audio.wav"

            extract.side_effect = audio_only
            provider.upload_audio.side_effect = upload
            provider.submit.return_value = "test-task"
            provider.result.return_value = result
            self.assertEqual(client.get("/").status_code, 200)
            invalid = client.post("/api/transcriptions?filename=test.mp4&speakers=1",
                                  content=b"video-fixture",
                                  headers={"Content-Type": "application/octet-stream"})
            self.assertEqual(invalid.status_code, 422)
            response = client.post("/api/transcriptions?filename=test.mp4&speakers=3",
                                   content=b"video-fixture",
                                   headers={"Content-Type": "application/octet-stream"})
            self.assertEqual(response.status_code, 202)
            job = client.get(f"/api/transcriptions/{response.json()['id']}").json()
            self.assertEqual(job["status"], "complete")
            self.assertEqual(job["task_id"], "test-task")
            self.assertEqual(job["result"], result)
            provider.submit.assert_called_once_with("oss://dashscope-instant/test/audio.wav", None, 3)
            self.assertTrue(extract.call_args.args[0].exists())
            self.assertFalse(extract.call_args.args[1].parent.exists())

    def test_audio_upload_converts_supported_formats_to_mono_wav(self):
        recordings = {}
        with TemporaryDirectory() as scratch:
            for extension in ("mp3", "m4a", "wav"):
                audio = Path(scratch) / f"recording.{extension}"
                subprocess.run([
                    get_ffmpeg_exe(), "-loglevel", "error", "-f", "lavfi",
                    "-i", "sine=frequency=440:duration=0.5:sample_rate=44100", "-ac", "2", str(audio),
                ], check=True, capture_output=True)
                recordings[extension] = audio.read_bytes()

        with TestClient(app) as client, patch.dict(os.environ, {
            "DASHSCOPE_WORKSPACE_ID": "ws-demo", "DASHSCOPE_API_KEY": "mock",
        }), patch("demo.FunASR") as factory:
            provider = factory.return_value

            def upload(audio):
                with wave.open(str(audio)) as wav:
                    self.assertEqual(wav.getnchannels(), 1)
                    self.assertEqual(wav.getframerate(), 16000)
                    self.assertGreater(wav.getnframes(), 0)
                return "oss://dashscope-instant/test/audio.wav"

            provider.upload_audio.side_effect = upload
            provider.submit.return_value = "mp3-task"
            provider.result.return_value = {"segments": []}
            for extension, recording in recordings.items():
                with self.subTest(extension=extension):
                    response = client.post("/api/transcriptions", params={"filename": f"meeting.{extension.upper()}"},
                                           content=recording, headers={"Content-Type": "application/octet-stream"})
                    self.assertEqual(response.status_code, 202)
                    job_id = response.json()["id"]
                    job = client.get(f"/api/transcriptions/{job_id}").json()
                    self.assertEqual(job["status"], "complete")
                    self.assertEqual(job["task_id"], "mp3-task")
                    piece = client.get(f"/api/history/{job_id}/media", headers={"Range": "bytes=0-31"})
                    self.assertEqual((piece.status_code, piece.content), (206, recording[:32]))
                    if extension == "m4a":
                        self.assertEqual(piece.headers["content-type"], "audio/mp4")
            self.assertEqual(provider.upload_audio.call_count, 3)

    def test_history_preserves_media_and_edits_and_retries_only_failed_stage(self):
        transcript = {"duration_seconds": 4.2, "segments": [{
            "id": "segment-0001", "start_seconds": 0, "end_seconds": 1,
            "text": "Alex will update the help page.", "speaker": 0,
        }]}
        analysis = {
            "title": "Project sync", "summary": "A short meeting",
            "points": [{"title": "Help page", "text": "An update", "evidence_ids": ["segment-0001"]}],
            "action_items": [{"text": "Update FAQ", "owner": "Alex", "due": None,
                              "evidence_ids": ["segment-0001"]}],
        }
        with TestClient(app) as client, patch.dict(os.environ, {
            "DASHSCOPE_WORKSPACE_ID": "ws-demo", "DASHSCOPE_API_KEY": "mock",
            "DEEPSEEK_API_KEY": "mock",
        }), patch("demo.extract_audio") as extract, patch("demo.FunASR") as factory, patch("demo.DeepSeek") as ai:
            provider = factory.return_value
            extract.side_effect = lambda source, audio: audio.write_bytes(b"wav")
            provider.submit.return_value = "provider-task"
            provider.result.side_effect = [ValueError("Task is still running"), transcript]
            provider.upload_audio.return_value = "oss://dashscope-instant/test/audio.wav"
            model = ai.return_value
            model.summarize.side_effect = [ValueError("temporary model error"), analysis]
            created = client.post("/api/transcriptions?filename=call.mp3&template=interview&auto_analyze=true",
                                  content=b"example audio", headers={"Content-Type": "application/octet-stream"})
            self.assertEqual(created.status_code, 202)
            job_id = created.json()["id"]
            record = f"/api/transcriptions/{job_id}"
            document = f"/api/documents/{job_id}"
            item = f"/api/history/{job_id}"
            self.assertEqual(client.get(record).json()["status"], "failed")
            self.assertEqual(client.post(f"{record}/retry").status_code, 202)
            provider.submit.assert_called_once()
            self.assertEqual(client.get(record).json()["analysis_status"], "failed")
            self.assertEqual(client.post(f"{document}/analysis").json(), analysis)
            self.assertEqual(model.summarize.call_count, 2)
            self.assertEqual(model.summarize.call_args.kwargs["template"], "interview")
            self.assertEqual(client.patch(item, json={"title": "采访"}).json(), {"title": "采访"})
            self.assertEqual(client.put(f"{document}/speakers/0", json={"name": "Alex"}).json(), {"0": "Alex"})
            payload = {"title": "校对稿", "summary": "已校对的概览", "revision": 0,
                       "groups": {"points": [{"title": "帮助页", "text": "更新帮助页"}],
                                  "action_items": [{"text": "更新 FAQ", "owner": "Alex", "due": "周五"}]}}
            self.assertEqual(client.put(f"{document}/notes", json=payload).status_code, 200)
            self.assertEqual(client.put(f"{document}/notes", json=payload).status_code, 409)
            with patch("demo.RUN_ID", "restarted"):
                self.assertEqual(client.get("/api/history").json()[0]["title"], "采访")
                saved = client.get(record).json()
                self.assertEqual(saved["edited_analysis"]["points"][0]["evidence_ids"], ["segment-0001"])
                self.assertEqual(saved["edited_analysis"]["action_items"][0]["due"], "周五")
                self.assertEqual(saved["speaker_names"], {"0": "Alex"})
                self.assertEqual(saved["analysis"]["summary"], "A short meeting")
                piece = client.get(f"{item}/media", headers={"Range": "bytes=0-6"})
                self.assertEqual((piece.status_code, piece.content), (206, b"example"))
            self.assertEqual(client.delete(item).status_code, 204)
            self.assertEqual(client.get("/api/history").json(), [])

    def test_meeting_followup_uses_cached_action_items_with_citations(self):
        with TestClient(app) as client, patch.dict(os.environ, {
            "DEEPSEEK_API_KEY": "mock",
        }), patch("demo.DeepSeek") as factory:
            model = factory.return_value
            model.summarize.return_value = {
                "summary": "上线安排。",
                "action_items": [{
                    "text": "更新帮助页", "owner": "Alex", "due": None,
                    "evidence_ids": ["segment-0001"],
                }],
            }
            doc = client.post("/api/texts", json={"text": "Alex 负责更新帮助页。"}).json()
            path = f"/api/documents/{doc['id']}"
            self.assertEqual(client.post(f"{path}/analysis").status_code, 200)
            response = client.post(f"{path}/questions", json={"question": "有哪些待办，分别由谁负责？"})
            self.assertEqual(response.status_code, 200)
            self.assertIn("负责人：Alex，期限：待确认", response.json()["answer"])
            self.assertEqual(response.json()["evidence_ids"], ["segment-0001"])
            model.answer.assert_not_called()

    def test_duplicate_file_reuses_record_or_transcript_for_another_template(self):
        import demo

        raw = b"the same recording"
        transcript = {"duration_seconds": 9.0, "segments": [
            {"id": "segment-0001", "start_seconds": 0.0, "end_seconds": 2.0, "text": "Launch on Friday."},
        ]}
        headers = {"Content-Type": "application/octet-stream"}
        with TestClient(app) as client, patch("demo.dashscope_credentials", return_value=("ws", "key")) as credentials, \
                patch("demo.extract_audio", side_effect=lambda source, audio: audio.write_bytes(b"wav")), \
                patch("demo.FunASR") as asr:
            provider = asr.return_value
            provider.upload_audio.return_value = "oss://dashscope-instant/test/audio.wav"
            provider.submit.return_value = "duplicate-test"
            provider.result.return_value = transcript
            first = client.post("/api/transcriptions?filename=original.mp3", content=raw, headers=headers).json()
            job = demo.read_job(first["id"])
            job.pop("content_hash")
            demo.write_job(first["id"], job)
            duplicate = client.post("/api/transcriptions?filename=renamed.mp3", content=raw, headers=headers).json()
            self.assertEqual(duplicate, {"id": first["id"], "reuse": "record"})
            alternate = client.post("/api/transcriptions?filename=renamed.mp3&template=interview",
                                    content=raw, headers=headers).json()
            self.assertEqual(alternate["reuse"], "transcript")
            self.assertNotEqual(alternate["id"], first["id"])
            self.assertEqual(client.get(f"/api/transcriptions/{alternate['id']}").json()["result"], transcript)
            self.assertEqual(len(client.get("/api/history").json()), 2)
            self.assertEqual(len(list(demo.HISTORY_ROOT.iterdir())), 2)
            credentials.assert_called_once()
            provider.submit.assert_called_once()

    def test_long_summary_resumes_at_merge_after_restart(self):
        transcript = {"duration_seconds": 100.0, "segments": [
            {"id": f"segment-{i:04d}", "start_seconds": i, "end_seconds": i + .5, "text": "原" * 640}
            for i in range(1, 21)
        ]}

        def summary(label, reference):
            return {"summary": label, "sections": [{"text": label, "evidence_ids": [reference]}]}

        first = summary("开始", "segment-0001")
        last = summary("结尾", "segment-0020")
        merged = summary("汇总", "segment-0020")
        with TestClient(app) as client, patch("demo.dashscope_credentials", return_value=("ws", "key")), \
                patch("demo.extract_audio", side_effect=lambda source, audio: audio.write_bytes(b"wav")), \
                patch("demo.FunASR") as asr, patch("demo.get_deepseek_key", return_value="mock"), \
                patch("text_ai.DeepSeek.complete", side_effect=[first, last, ValueError("merge failed"), merged]) as model:
            asr.return_value.upload_audio.return_value = "oss://dashscope-instant/test/audio.wav"
            asr.return_value.submit.return_value = "resume-test"
            asr.return_value.result.return_value = transcript
            response = client.post("/api/transcriptions?filename=meeting.mp3", content=b"recording",
                                   headers={"Content-Type": "application/octet-stream"})
            job_id = response.json()["id"]
            url = f"/api/documents/{job_id}/analysis"
            self.assertEqual(client.post(url).status_code, 502)
            job = client.get(f"/api/transcriptions/{job_id}").json()
            self.assertNotIn("analysis_checkpoint", job)
            self.assertEqual(job["analysis_progress"], {"completed": 2, "total": 2, "stage": "merging"})
            with patch("demo.RUN_ID", "restarted"):
                self.assertEqual(client.post(url).json()["summary"], "汇总")
            self.assertEqual(model.call_count, 4)
            self.assertEqual(len(model.call_args.args[1]), 2)

    def test_transcript_correction_drives_qa_and_keeps_reviewed_notes_until_regeneration_succeeds(self):
        with TestClient(app) as client, patch.dict(os.environ, {
            "DEEPSEEK_API_KEY": "mock",
        }), patch("demo.DeepSeek") as factory:
            model = factory.return_value
            old = {"title": "误识别的草稿", "summary": "周四上线"}
            new = {"title": "重新生成", "summary": "周五上线"}
            model.summarize.side_effect = [old, ValueError("temporary failure"), new]
            model.answer.return_value = {"answer": "周五上线", "evidence_ids": ["segment-0001"]}
            doc = client.post("/api/transcripts", json={"duration_seconds": 4.0, "segments": [
                {"start_seconds": 0.5, "end_seconds": 1.1, "text": "周四上线。"},
            ]}).json()
            path = f"/api/documents/{doc['id']}"
            status = f"/api/transcriptions/{doc['id']}"
            self.assertEqual(client.post(f"{path}/analysis").json(), old)
            edits = {"title": "人工稿", "summary": "等待核对上线时间", "groups": {}, "revision": 0}
            self.assertEqual(client.put(f"{path}/notes", json=edits).status_code, 200)
            patch_path = f"{path}/segments/segment-0001"
            payload = {"text": "周五上线。", "revision": 0}
            self.assertEqual(client.put(patch_path, json=payload).json(),
                             {"text": "周五上线。", "revision": 1, "notes_stale": True})
            self.assertEqual(client.put(patch_path, json=payload).status_code, 409)
            self.assertEqual(client.post(f"{path}/questions", json={"question": "哪天上线？"}).status_code, 200)
            self.assertEqual(model.answer.call_args.args[1][0]["text"], "周五上线。")
            self.assertEqual(client.get(status).json()["result"]["segments"][0]["text"], "周四上线。")
            self.assertEqual(client.post(f"{path}/analysis?refresh=true").status_code, 502)
            self.assertEqual(client.get(status).json()["edited_analysis"]["title"], "人工稿")
            self.assertEqual(client.post(f"{path}/analysis?refresh=true").json(), new)
            record = client.get(status).json()
            self.assertEqual(record["analysis_source_revision"], 1)
            self.assertEqual(record["previous_analysis"]["title"], "人工稿")
            self.assertIsNone(record["edited_analysis"])
            self.assertEqual(model.summarize.call_args.args[0][0]["text"], "周五上线。")
