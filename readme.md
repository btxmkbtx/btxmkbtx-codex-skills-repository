# Local Codex Skills

这个目录保存本地 Codex skills。每个 skill 都包含独立的 `SKILL.md` 说明，部分 skill 还带有可直接运行的脚本。

## exec-bilibili-download

用于处理 B 站视频链接或 BV 号。可以下载当前环境可访问的视频流并合成 MP4，也可以提取官方字幕；如果没有官方字幕，还可以下载音频并准备给 ASR 转写使用。

主要脚本：

- `scripts/bilibili_download_video.py`：下载视频和音频流，并使用 `ffmpeg` 合成 MP4。
- `scripts/bilibili_transcript.py`：获取官方字幕，或下载 ASR 可用的音频。

## exec-asr-read-wav

用于把本地音频或视频文件转写成文本。默认使用本地 `mlx-whisper` 工作流，输出普通文本、SRT 字幕、分段 JSON 和 metadata，适合在总结、分析音视频内容前先生成 transcript。

主要脚本：

- `scripts/transcribe_audio.py`：接收音频/视频输入，生成 `transcript.txt`、`transcript.srt`、`transcript.json` 和 `metadata.json`。

## generate-prodcast-jp-voicevox

用于从日语 Markdown 或脚本文本生成带旁白的 PPT 风格视频。流程包括按段落拆分文本、逐段调用本地 VOICEVOX TTS 生成音频、为每段生成一页幻灯片内容，最后用 `ffmpeg` 合成为 MP4。

主要脚本：

- `scripts/make_video.py`：推荐的一体化生成入口，支持生成/校验幻灯片内容并合成最终视频。

