from pathlib import Path
import re
from time import monotonic, sleep
from urllib.parse import urlsplit
from uuid import uuid4

import httpx


MODEL = "fun-asr"
DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/api/v1"


class FunASR:
    def __init__(self, client: httpx.Client, workspace_id: str, key: str):
        if not re.fullmatch(r"[a-zA-Z0-9-]+", workspace_id):
            raise ValueError("Invalid DASHSCOPE_WORKSPACE_ID.")
        self.client = client
        self.base_url = DASHSCOPE_BASE_URL
        # The shared endpoint accepts this workspace's file-transcription jobs.
        self.headers = {
            "Authorization": f"Bearer {key}",
            "X-DashScope-WorkSpace": workspace_id,
        }

    def upload_audio(self, audio: Path) -> str:
        response = self.client.get(
            f"{self.base_url}/uploads",
            headers={**self.headers, "Content-Type": "application/json"},
            params={"action": "getPolicy", "model": MODEL},
        )
        response.raise_for_status()
        policy = response.json()["data"]
        host = urlsplit(policy["upload_host"])
        if (host.scheme != "https" or not host.hostname
                or not host.hostname.endswith(".oss-cn-beijing.aliyuncs.com")
                or host.username or host.port not in (None, 443)
                or host.path not in ("", "/") or host.query or host.fragment):
            raise ValueError("Model Studio returned an unexpected OSS upload host.")
        if policy["x_oss_object_acl"] != "private":
            raise ValueError("Model Studio did not return a private upload policy.")
        size = audio.stat().st_size
        max_mb = int(policy["max_file_size_mb"])
        if size <= 44 or size > max_mb * 1_000_000:
            raise ValueError(f"Extracted WAV is empty or exceeds the {max_mb} MB upload limit.")

        filename = f"{uuid4().hex}.wav"
        object_key = f"{policy['upload_dir'].rstrip('/')}/{filename}"
        fields = {
            "OSSAccessKeyId": policy["oss_access_key_id"],
            "Signature": policy["signature"],
            "policy": policy["policy"],
            "x-oss-object-acl": policy["x_oss_object_acl"],
            "x-oss-forbid-overwrite": policy["x_oss_forbid_overwrite"],
            "key": object_key,
            "success_action_status": "200",
        }
        with audio.open("rb") as stream:
            upload = self.client.post(
                policy["upload_host"],
                data=fields,
                files={"file": (filename, stream, "audio/wav")},
            )
        upload.raise_for_status()
        return f"oss://{object_key}"

    def submit(self, audio_url: str, language: str | None, speakers: int | None) -> str:
        source = urlsplit(audio_url)
        temporary = source.scheme == "oss" and source.hostname == "dashscope-instant" and source.path
        if (not temporary and source.scheme not in ("http", "https")) or not source.hostname or source.username:
            raise ValueError("Supply an accessible HTTP(S) audio URL or a Model Studio temporary URL.")
        headers = {**self.headers, "X-DashScope-Async": "enable"}
        if temporary:
            headers["X-DashScope-OssResourceResolve"] = "enable"
        parameters = {"channel_id": [0]}
        if language:
            parameters["language_hints"] = [language]
        if speakers is not None:
            parameters.update(diarization_enabled=True, speaker_count=speakers)
        response = self.client.post(
            f"{self.base_url}/services/audio/asr/transcription",
            headers=headers,
            json={"model": MODEL, "input": {"file_urls": [audio_url]}, "parameters": parameters},
        )
        response.raise_for_status()
        return response.json()["output"]["task_id"]

    def result(self, task_id: str, *, timeout: float = 300, interval: float = 3) -> dict:
        if not re.fullmatch(r"[a-zA-Z0-9-]+", task_id):
            raise ValueError("Invalid task ID.")
        deadline = monotonic() + timeout
        while True:
            response = self.client.get(f"{self.base_url}/tasks/{task_id}", headers=self.headers)
            response.raise_for_status()
            task = response.json()["output"]
            status = task["task_status"]
            if status == "SUCCEEDED":
                result = task["results"][0]
                if result["subtask_status"] != "SUCCEEDED":
                    raise ValueError(f"File transcription failed ({result.get('code', 'unknown')}).")
                result_url = result["transcription_url"]
                if urlsplit(result_url).scheme != "https":
                    raise ValueError("Expected an HTTPS transcription result URL.")
                # The result URL is already signed. Do not send the API key to it.
                download = self.client.get(result_url)
                download.raise_for_status()
                return normalize_result(download.json())
            if status not in ("PENDING", "RUNNING"):
                raise ValueError(f"Transcription task ended with status {status}.")
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise ValueError(f"Task {task_id} is still running. Retry using the result command.")
            sleep(min(interval, remaining))


def normalize_result(result: dict) -> dict:
    properties = result["properties"]
    duration = properties.get("original_duration_in_milliseconds")
    if duration is None:
        duration = properties["original_duration"]
    sentences = (
        sentence for channel in result["transcripts"] for sentence in channel["sentences"]
    )
    segments = []
    for sentence in sorted(sentences, key=lambda item: item["begin_time"]):
        text = sentence["text"].strip()
        if not text:
            continue
        segment = {
            "id": f"segment-{len(segments) + 1:04}",
            "start_seconds": sentence["begin_time"] / 1000,
            "end_seconds": sentence["end_time"] / 1000,
            "text": text,
        }
        if sentence.get("speaker_id") is not None:
            segment["speaker"] = sentence["speaker_id"]
        segments.append(segment)
    return {
        "provider": "aliyun-model-studio",
        "model": MODEL,
        "duration_seconds": duration / 1000,
        "timestamp_type": "provider_sentence",
        "segments": segments,
    }
