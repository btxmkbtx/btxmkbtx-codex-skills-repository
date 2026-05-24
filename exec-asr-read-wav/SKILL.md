---
name: exec-asr-read-wav
description: Transcribe local WAV/audio/video files into readable text and SRT subtitles using local ASR with mlx-whisper. Use when the user asks to read, understand, transcribe, summarize, or extract text from .wav/.mp3/.m4a/.mp4 audio content using exec-asr-read-wav, especially on Apple Silicon Macs.
---

# ASR Read WAV Workflow

Use this skill to turn local audio/video files into text before summarizing or analyzing them.

## Environment

Prefer the workspace ASR virtual environment if present:

```bash
.venv-asr/bin/python
```

If missing, create it and install the ASR package:

```bash
python3 -m venv .venv-asr
.venv-asr/bin/python -m pip install -U pip setuptools wheel
.venv-asr/bin/python -m pip install mlx-whisper
```

`mlx-whisper` is preferred on Apple Silicon. It downloads the selected model from Hugging Face on first use.

## Transcribe

Run the bundled script from this skill directory:

```bash
.venv-asr/bin/python skills/exec-asr-read-wav/scripts/transcribe_audio.py \
  "<INPUT_AUDIO_OR_VIDEO>" \
  --out "<OUTPUT_DIR>" \
  --language zh
```

Defaults:

- Model: `mlx-community/whisper-large-v3-turbo`
- Task: `transcribe`
- Language: `zh`
- Outputs: `transcript.txt`, `transcript.srt`, `transcript.json`, `metadata.json`

For other languages, pass `--language ja`, `--language en`, etc. If uncertain, omit or adjust the language after a short test.

## Output handling

After transcription:

1. Read `transcript.txt` for analysis/summarization.
2. Use `transcript.srt` when the user needs subtitles with timestamps.
3. Use `transcript.json` for segment-level data or debugging.

Recommended output path:

```text
outputs/asr/<job-name>/
```

## Notes

- ASR output is generated from audio and can contain recognition errors.
- Prefer official subtitles/transcripts when available; use ASR as a fallback or for raw recordings.
- Do not send private audio to external ASR services unless the user explicitly approves. This workflow is local by default.
- The script can also accept video files; it converts non-WAV media to mono 16 kHz WAV with `ffmpeg` when available.
