#!/usr/bin/env python3
"""Transcribe audio/video files with mlx-whisper and write txt/srt/json outputs.

Designed for the local OpenClaw workspace ASR venv at .venv-asr, but can be run
from any Python environment that has mlx-whisper installed.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_MODEL = "mlx-community/whisper-large-v3-turbo"


def slugify(value: str) -> str:
    stem = Path(value).stem or "audio"
    stem = re.sub(r"[^0-9A-Za-z._-]+", "-", stem).strip("-._")
    return stem or "audio"


def srt_time(t: float) -> str:
    ms = int(round(float(t) * 1000))
    h = ms // 3_600_000
    ms %= 3_600_000
    m = ms // 60_000
    ms %= 60_000
    s = ms // 1000
    ms %= 1000
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def write_srt(segments: list[dict], path: Path) -> None:
    lines: list[str] = []
    for i, seg in enumerate(segments, 1):
        text = (seg.get("text") or "").strip()
        if not text:
            continue
        lines += [str(i), f"{srt_time(seg.get('start', 0))} --> {srt_time(seg.get('end', 0))}", text, ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def maybe_convert_to_wav(input_path: Path, workdir: Path, sample_rate: int = 16000) -> Path:
    """Convert unsupported/large media to mono WAV when ffmpeg is available.

    mlx-whisper can read many formats through its own loader, but converting via
    ffmpeg makes behavior predictable for videos and odd containers.
    """
    if input_path.suffix.lower() == ".wav":
        return input_path
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return input_path
    wav = workdir / "input.wav"
    cmd = [ffmpeg, "-y", "-i", str(input_path), "-ar", str(sample_rate), "-ac", "1", str(wav)]
    subprocess.run(cmd, check=True)
    return wav


def main() -> int:
    ap = argparse.ArgumentParser(description="Transcribe audio/video with mlx-whisper")
    ap.add_argument("input", help="Path to audio/video file, e.g. audio.wav")
    ap.add_argument("--out", help="Output directory. Defaults to outputs/asr/<input-stem>")
    ap.add_argument("--language", default="zh", help="Language code, e.g. zh, ja, en. Default: zh")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"HF repo/model. Default: {DEFAULT_MODEL}")
    ap.add_argument("--task", default="transcribe", choices=["transcribe", "translate"])
    ap.add_argument("--no-convert", action="store_true", help="Do not pre-convert non-wav media with ffmpeg")
    ap.add_argument("--verbose", action="store_true", help="Print segment-level progress")
    args = ap.parse_args()

    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        raise SystemExit(f"Input not found: {input_path}")

    outdir = Path(args.out).expanduser().resolve() if args.out else Path.cwd() / "outputs" / "asr" / slugify(str(input_path))
    outdir.mkdir(parents=True, exist_ok=True)

    try:
        import mlx_whisper
    except Exception as exc:
        raise SystemExit(
            "mlx-whisper is not installed in this Python environment. "
            "Install it first, e.g. `python3 -m venv .venv-asr && .venv-asr/bin/pip install mlx-whisper`."
        ) from exc

    media_path = input_path if args.no_convert else maybe_convert_to_wav(input_path, outdir)

    result = mlx_whisper.transcribe(
        str(media_path),
        path_or_hf_repo=args.model,
        language=args.language or None,
        task=args.task,
        verbose=args.verbose,
    )

    text = (result.get("text") or "").strip()
    segments = result.get("segments") or []

    json_path = outdir / "transcript.json"
    txt_path = outdir / "transcript.txt"
    srt_path = outdir / "transcript.srt"
    meta_path = outdir / "metadata.json"

    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    txt_path.write_text(text + "\n", encoding="utf-8")
    write_srt(segments, srt_path)
    meta_path.write_text(
        json.dumps(
            {
                "input": str(input_path),
                "media_used": str(media_path),
                "model": args.model,
                "language": args.language,
                "task": args.task,
                "segments": len(segments),
                "text_chars": len(text),
                "txt": str(txt_path),
                "srt": str(srt_path),
                "json": str(json_path),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(json.dumps(json.loads(meta_path.read_text(encoding="utf-8")), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
