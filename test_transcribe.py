import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase
import wave

import httpx

from fun_asr import FunASR
from transcribe import extract_audio, get_ffmpeg_exe


class TranscriptionTest(TestCase):
    def test_temporary_upload_sends_private_audio_and_resolves_internal_url(self):
        calls = []

        def mock_api(request):
            calls.append(request.url.path)
            if request.url.path == "/api/v1/uploads":
                self.assertEqual(request.method, "GET")
                self.assertEqual(request.url.params["model"], "fun-asr")
                return httpx.Response(200, json={"data": {
                    "upload_dir": "dashscope-instant/test",
                    "upload_host": "https://example.oss-cn-beijing.aliyuncs.com",
                    "x_oss_object_acl": "private",
                    "x_oss_forbid_overwrite": "true",
                    "max_file_size_mb": 1,
                    "oss_access_key_id": "temporary",
                    "signature": "test-signature",
                    "policy": "test-policy",
                }})
            if request.url.host.endswith(".oss-cn-beijing.aliyuncs.com"):
                self.assertNotIn("Authorization", request.headers)
                self.assertIn(b"audio/wav", request.read())
                self.assertIn(b"private", request.content)
                self.assertIn(b"RIFF", request.content)
                return httpx.Response(200)
            self.assertEqual(request.headers["X-DashScope-OssResourceResolve"], "enable")
            url = json.loads(request.content)["input"]["file_urls"][0]
            self.assertRegex(url, r"^oss://dashscope-instant/test/[a-f0-9]{32}\.wav$")
            return httpx.Response(200, json={"output": {"task_id": "local-demo"}})

        with TemporaryDirectory() as folder, httpx.Client(transport=httpx.MockTransport(mock_api)) as client:
            audio = Path(folder) / "audio.wav"
            with wave.open(str(audio), "wb") as stream:
                stream.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                stream.writeframes(b"\0" * 200)
            provider = FunASR(client, "ws-demo", "test-key")
            self.assertEqual(provider.submit(provider.upload_audio(audio), None, None), "local-demo")
        self.assertEqual(len(calls), 3)

    def test_shared_endpoint_targets_explicit_workspace(self):
        with httpx.Client() as client:
            provider = FunASR(client, "ws-demo", "test-key")
            self.assertEqual(provider.base_url, "https://dashscope.aliyuncs.com/api/v1")
            self.assertEqual(provider.headers["X-DashScope-WorkSpace"], "ws-demo")

    def test_extracts_mono_wav_from_video(self):
        with TemporaryDirectory() as tmp:
            video = Path(tmp) / "synthetic.mkv"
            audio = Path(tmp) / "audio.wav"
            subprocess.run(
                [
                    get_ffmpeg_exe(), "-v", "error", "-f", "lavfi",
                    "-i", "color=c=black:s=160x120:r=5", "-f", "lavfi",
                    "-i", "sine=frequency=440:sample_rate=16000", "-t", "1",
                    "-c:v", "mpeg4", "-c:a", "pcm_s16le", str(video),
                ],
                check=True,
            )
            extract_audio(video, audio)
            with wave.open(str(audio)) as wav:
                self.assertEqual((wav.getnchannels(), wav.getframerate()), (1, 16000))
                self.assertEqual(wav.getnframes(), 16000)

    def test_async_request_preserves_sentence_offsets_and_protects_key(self):
        audio_url = "https://sample.example/audio.opus"
        result_url = "https://result.example/transcript.json?signature=mock"
        steps = []

        def mock_api(request):
            steps.append(request.url.path)
            if str(request.url) == result_url:
                self.assertEqual(request.method, "GET")
                self.assertNotIn("Authorization", request.headers)
                self.assertNotIn("X-DashScope-WorkSpace", request.headers)
                return httpx.Response(200, json={
                    "properties": {"original_duration_in_milliseconds": 31000},
                    "transcripts": [{"sentences": [
                        {"begin_time": 30375, "end_time": 30855, "text": "最后一句", "speaker_id": 1},
                        {"begin_time": 125, "end_time": 725, "text": "第一句", "speaker_id": 0},
                    ]}],
                })
            self.assertEqual(request.url.host, "dashscope.aliyuncs.com")
            self.assertEqual(request.headers["Authorization"], "Bearer test-key")
            self.assertEqual(request.headers["X-DashScope-WorkSpace"], "llm-demo")
            if request.url.path.endswith("/audio/asr/transcription"):
                self.assertEqual(request.method, "POST")
                self.assertEqual(request.headers["X-DashScope-Async"], "enable")
                self.assertEqual(json.loads(request.content), {
                    "model": "fun-asr",
                    "input": {"file_urls": [audio_url]},
                    "parameters": {"channel_id": [0], "language_hints": ["en"], "diarization_enabled": True,
                                   "speaker_count": 2},
                })
                return httpx.Response(200, json={"output": {"task_id": "demo-id"}})
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/api/v1/tasks/demo-id")
            task = {"task_status": "RUNNING"}
            if steps.count(request.url.path) == 2:
                task = {"task_status": "SUCCEEDED", "results": [
                    {"subtask_status": "SUCCEEDED", "transcription_url": result_url}
                ]}
            return httpx.Response(200, json={"output": task})

        with httpx.Client(transport=httpx.MockTransport(mock_api)) as client:
            provider = FunASR(client, "llm-demo", "test-key")
            transcript = provider.result(provider.submit(audio_url, "en", 2), interval=0)
        self.assertEqual(len(steps), 4)
        self.assertEqual(transcript["duration_seconds"], 31)
        self.assertEqual([part["speaker"] for part in transcript["segments"]], [0, 1])
        self.assertEqual(
            [(part["start_seconds"], part["end_seconds"]) for part in transcript["segments"]],
            [(0.125, 0.725), (30.375, 30.855)],
        )
