# Bilibili 视频字幕稿与视频下载工作流

> 目的：在不绕过登录、付费、会员、DRM 或其他访问控制的前提下，获取当前账号/当前环境可访问的 Bilibili 视频字幕、音频，必要时生成 ASR 文字稿，并可下载可访问的视频流。

## 实验视频

- URL: `https://www.bilibili.com/video/BV1nRXsBTEyG/`
- BV: `BV1nRXsBTEyG`
- 标题：`【会员专享】财富自由团专享，如何一年赚到1.6亿`
- `aid`: `116295047582873`
- `cid`: `36997106793`

本次未使用 cookie、未登录、未绕过权限。

## 总体决策树

1. 从链接中提取 `BV` 号。
2. 调用 B 站元数据接口获取 `aid / cid / title`。
3. 优先检查官方字幕。
4. 如果有官方字幕：下载 JSON，并转换为 `.txt` / `.srt`。
5. 如果没有官方字幕：获取音频流，转成 ASR 友好的 WAV。
6. 用 ASR 工具生成文字稿。
7. 如果需要视频文件：获取 DASH 的视频流和音频流，用 `ffmpeg` 合并为 `.mp4`。

## 1. 获取元数据

接口：

```text
https://api.bilibili.com/x/web-interface/view?bvid=<BV_ID>
```

需要请求头：

```text
User-Agent: Mozilla/5.0 ...
Referer: https://www.bilibili.com/video/<BV_ID>/
```

返回中关键字段：

- `data.aid`
- `data.bvid`
- `data.title`
- `data.pages[0].cid`
- `data.pages[0].part`

## 2. 优先获取官方字幕

接口：

```text
https://api.bilibili.com/x/player/wbi/v2?bvid=<BV_ID>&cid=<CID>
```

关键字段：

```json
{
  "data": {
    "need_login_subtitle": true,
    "subtitle": {
      "subtitles": []
    }
  }
}
```

如果 `data.subtitle.subtitles` 非空，每个字幕项通常会包含：

- `lan`
- `lan_doc`
- `subtitle_url`

字幕 JSON 通常形如：

```json
{
  "body": [
    { "from": 1.23, "to": 4.56, "content": "字幕内容" }
  ]
}
```

转换规则：

- `.txt`: 按 `body[].content` 逐行输出。
- `.srt`: 用 `from/to` 生成时间轴。

本次实验结果：

- `subtitle.subtitles`: 空数组
- `need_login_subtitle`: `true`
- 结论：当前未登录环境下拿不到官方字幕。

## 3. 没有字幕时：下载音频用于 ASR

接口：

```text
https://api.bilibili.com/x/player/playurl?bvid=<BV_ID>&cid=<CID>&fnval=16&fourk=1
```

关键字段：

- `data.dash.audio[]`
- `data.dash.video[]`

下载最高码率音频并转 WAV：

```bash
ffmpeg -y \
  -headers "Referer: https://www.bilibili.com/video/<BV_ID>/\r\nUser-Agent: Mozilla/5.0\r\n" \
  -i "<AUDIO_BASE_URL>" \
  -vn -acodec copy audio.m4a

ffmpeg -y -i audio.m4a -ar 16000 -ac 1 audio.wav
```

本次已生成：

```text
outputs/bilibili_transcripts/BV1nRXsBTEyG/audio.wav
```

音频长度：约 `573.31` 秒，即 `9分33秒`。

## 4. ASR 转文字稿

可选方案：

### 本地 faster-whisper

```bash
faster-whisper audio.wav --language zh --output_format srt --output_dir .
```

### OpenAI Whisper / 其他云 ASR

上传 `audio.wav`，指定中文识别，输出文本或 SRT。

### Gemini / 多模态模型

如果模型接口支持音频输入，也可以直接上传 `audio.wav` 请求转写。

注意：ASR 是从音频“生成转录稿”，不是拿官方字幕；准确率会受到音质、口音、多人说话、背景音乐影响。

## 5. 下载可访问视频并合并音频

仍使用 `playurl` 接口返回的 DASH 流：

- 视频流：`data.dash.video[]`
- 音频流：`data.dash.audio[]`

合并命令：

```bash
ffmpeg -y \
  -headers "Referer: https://www.bilibili.com/video/<BV_ID>/\r\nUser-Agent: Mozilla/5.0\r\n" \
  -i "<VIDEO_BASE_URL>" \
  -headers "Referer: https://www.bilibili.com/video/<BV_ID>/\r\nUser-Agent: Mozilla/5.0\r\n" \
  -i "<AUDIO_BASE_URL>" \
  -map 0:v:0 -map 1:a:0 \
  -c copy \
  -movflags +faststart \
  output.mp4
```

本次已生成：

```text
outputs/bilibili_videos/BV1nRXsBTEyG/BV1nRXsBTEyG.mp4
```

验证结果：

```json
{
  "video": "h264 852x480",
  "audio": "aac",
  "duration": "573.311667",
  "size": "12685430 bytes"
}
```

本次选中的流：

```json
{
  "quality": 32,
  "accept_description": ["高清 1080P", "高清 720P", "清晰 480P", "流畅 360P"],
  "selected_video": {
    "id": 32,
    "bandwidth": 38027,
    "codecs": "avc1.64001F"
  },
  "selected_audio": {
    "id": 30280,
    "bandwidth": 133608,
    "codecs": "mp4a.40.2"
  }
}
```

说明：虽然 `accept_description` 中可能列出 1080P/720P 等档位，但未登录/无权限接口实际返回的可访问视频流可能只有较低清晰度。本次实际文件为 `852x480`。

## 6. 已放入 workspace 的脚本

### 字幕/音频脚本

```bash
python3 scripts/bilibili_transcript.py "https://www.bilibili.com/video/BV1nRXsBTEyG/" \
  --out outputs/bilibili_transcripts/BV1nRXsBTEyG \
  --download-audio
```

功能：

- 获取元数据
- 检查官方字幕
- 有字幕则输出 `.json/.txt/.srt`
- 无字幕且加 `--download-audio` 时，下载音频并生成 `audio.wav`

### 视频下载脚本

```bash
python3 scripts/bilibili_download_video.py "https://www.bilibili.com/video/BV1nRXsBTEyG/" \
  --outdir outputs/bilibili_videos
```

功能：

- 获取元数据
- 获取当前环境可访问的 DASH 视频/音频流
- 用 `ffmpeg` 合并为 MP4
- 输出 `metadata.json` 和 `playurl.json`

## 7. 边界与注意事项

- 不使用 cookie 时，只能获取公开视频或未登录环境可访问的流。
- 会员/付费/登录限制内容，接口可能只返回预览或低清流。
- 不应绕过 DRM、付费墙或访问控制。
- B 站返回的 `baseUrl` 有时效，过期后需要重新调用 `playurl`。
- 官方字幕优先级高于 ASR，因为官方字幕通常更准确且已有时间轴。
- ASR 适合作为“无字幕时的兜底方案”。
