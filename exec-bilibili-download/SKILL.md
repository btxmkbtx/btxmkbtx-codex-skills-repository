---
name: exec-bilibili-download
description: Download Bilibili videos and extract official subtitles or ASR-ready audio using bundled Python scripts. Use when the user asks to get Bilibili/B站/哔哩哔哩 video subtitles, transcripts, audio, or downloadable MP4s from a BV/video URL using exec-bilibili-download.
---

# Bilibili Download / Transcript Workflow

Use this skill for Bilibili video URLs when the task is to download the currently accessible video, extract official subtitles, or prepare audio for ASR transcription.

Respect access boundaries:

- Do not bypass login, paid membership, DRM, or other access controls.
- By default, use only streams/subtitles returned to the current unauthenticated/current environment.
- If the user provides cookies or account-specific access, confirm they are allowed to use that access before using it.
- Tell the user when a会员/付费 video only returns preview or low-resolution streams.

## Bundled scripts

Resolve paths relative to this skill directory.

### Extract subtitles or ASR-ready audio

```bash
python3 scripts/bilibili_transcript.py "<BILIBILI_URL_OR_BVID>" \
  --out "<OUTPUT_DIR>" \
  --download-audio
```

Behavior:

- Fetches metadata from `x/web-interface/view`.
- Checks official subtitles from `x/player/wbi/v2`.
- If official subtitles exist, writes `.json`, `.txt`, and `.srt` files.
- If no official subtitles exist and `--download-audio` is set, downloads the best accessible audio stream and creates `audio.wav` for ASR.

### Download currently accessible MP4

```bash
python3 scripts/bilibili_download_video.py "<BILIBILI_URL_OR_BVID>" \
  --outdir "<OUTPUT_ROOT>"
```

Behavior:

- Fetches metadata and current DASH play URLs.
- Selects the best accessible video and audio streams returned by the API.
- Uses `ffmpeg` to mux them into `<OUTPUT_ROOT>/<BV>/<BV>.mp4`.
- Writes `metadata.json` and `playurl.json` beside the MP4.

## Recommended output locations

Use workspace-relative outputs unless the user specifies otherwise:

```text
outputs/bilibili_transcripts/<BV>/
outputs/bilibili_videos/<BV>/
```

## ASR after audio extraction

If `audio.wav` is created and the user wants a transcript, use an available ASR option:

- Local `faster-whisper`/`whisper` if installed.
- A configured cloud speech-to-text or multimodal model if available and allowed.

Clarify that ASR output is generated from audio and may be less accurate than official subtitles.

## More detail

For implementation details and the original experiment notes, read `references/workflow.md` only when needed.
