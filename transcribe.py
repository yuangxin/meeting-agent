import argparse
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import httpx
from dotenv import load_dotenv
from imageio_ffmpeg import get_ffmpeg_exe

from fun_asr import FunASR


def extract_audio(source: Path, audio: Path) -> None:
    result = subprocess.run(
        [
            get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
            "-i", str(source), "-map", "0:a:0", "-ac", "1", "-ar", "16000",
            "-c:a", "pcm_s16le", str(audio),
        ],
        capture_output=True,
        text=True,
        errors="replace",
    )
    if result.returncode != 0:
        raise ValueError(f"Could not extract the first audio track: {result.stderr.strip()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract video audio and run Fun-ASR transcription.")
    commands = parser.add_subparsers(dest="command", required=True)
    extract = commands.add_parser("extract", help="Extract mono WAV from a local video.")
    extract.add_argument("video", type=Path)
    extract.add_argument("--output", required=True, type=Path)
    submit = commands.add_parser("url", help="Transcribe audio at an accessible HTTP(S) URL.")
    submit.add_argument("audio_url")
    local = commands.add_parser("local", help="Extract and upload audio from a local video, then transcribe.")
    local.add_argument("video", type=Path)
    for command in (submit, local):
        command.add_argument("--output", required=True, type=Path)
        command.add_argument("--language", metavar="CODE", help="Language hint, e.g. zh or en.")
        command.add_argument("--speakers", type=int, choices=range(2, 101), metavar="2-100",
                             help="Enable speaker separation with an expected count for mono audio.")
    resume = commands.add_parser("result", help="Retrieve a previously submitted task.")
    resume.add_argument("task_id")
    resume.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("Output already exists. Choose a new path.")

    try:
        if args.command == "extract":
            if not args.video.is_file() or output.suffix.lower() != ".wav":
                parser.error("Supply an existing video and a .wav output path.")
            output.parent.mkdir(parents=True, exist_ok=True)
            extract_audio(args.video.resolve(), output)
            print(f"Saved audio to {output}")
            return

        load_dotenv(Path(__file__).parent / ".env")
        workspace_id = os.getenv("DASHSCOPE_WORKSPACE_ID")
        key = os.getenv("DASHSCOPE_API_KEY")
        if not workspace_id or not key:
            parser.error("Set DASHSCOPE_WORKSPACE_ID and DASHSCOPE_API_KEY in .env.")
        with httpx.Client(timeout=45.0) as client:
            provider = FunASR(client, workspace_id, key)
            if args.command == "result":
                task_id = args.task_id
            else:
                if args.command == "local":
                    if not args.video.is_file():
                        parser.error("Supply an existing local video path.")
                    with TemporaryDirectory() as scratch:
                        audio = Path(scratch) / "audio.wav"
                        extract_audio(args.video.resolve(), audio)
                        audio_url = provider.upload_audio(audio)
                    print("Audio uploaded to Model Studio temporary storage.", flush=True)
                else:
                    audio_url = args.audio_url
                task_id = provider.submit(audio_url, args.language, args.speakers)
                print(f"Task ID: {task_id}", flush=True)
            transcript = provider.result(task_id)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as handle:
            json.dump({"task_id": task_id, **transcript}, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    except httpx.HTTPStatusError as error:
        try:
            payload = error.response.json()
        except ValueError:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        code = payload.get("code", "")
        request_id = payload.get("request_id") or error.response.headers.get("x-request-id", "")
        detail = f" ({code})" if isinstance(code, str) and re.fullmatch(r"[A-Za-z._-]{1,80}", code) else ""
        trace = f" Request ID: {request_id}" if isinstance(request_id, str) and re.fullmatch(
            r"[A-Za-z0-9-]{8,80}", request_id
        ) else ""
        parser.exit(1, f"Model Studio request returned HTTP {error.response.status_code}{detail}.{trace}\n")
    except httpx.RequestError as error:
        parser.exit(1, f"Model Studio connection failed ({type(error).__name__}).\n")
    except (KeyError, TypeError, IndexError):
        parser.exit(1, "Model Studio returned an unexpected transcription response.\n")
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Saved {len(transcript['segments'])} sentences to {output}")


if __name__ == "__main__":
    main()
