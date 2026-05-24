#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, re, subprocess, urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124 Safari/537.36"

def req_json(url: str, referer: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer}), timeout=30) as r:
        return json.load(r)

def bvid_of(s: str) -> str:
    m = re.search(r"BV[0-9A-Za-z]+", s)
    if not m:
        raise SystemExit("No BV id found")
    return m.group(0)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url_or_bvid")
    ap.add_argument("--outdir", default="outputs/bilibili_videos")
    args = ap.parse_args()

    bvid = bvid_of(args.url_or_bvid)
    referer = f"https://www.bilibili.com/video/{bvid}/"
    outdir = Path(args.outdir) / bvid
    outdir.mkdir(parents=True, exist_ok=True)

    view = req_json(f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}", referer)
    if view.get("code") != 0:
        raise SystemExit(f"view API failed: {view}")
    page = view["data"]["pages"][0]
    cid = page["cid"]
    meta = {
        "bvid": bvid,
        "aid": view["data"].get("aid"),
        "cid": cid,
        "title": view["data"].get("title"),
        "part": page.get("part"),
    }

    play = req_json(f"https://api.bilibili.com/x/player/playurl?bvid={bvid}&cid={cid}&fnval=16&fourk=1", referer)
    (outdir / "playurl.json").write_text(json.dumps(play, ensure_ascii=False, indent=2), encoding="utf-8")
    data = play.get("data") or {}
    dash = data.get("dash") or {}
    videos = dash.get("video") or []
    audios = dash.get("audio") or []
    if not videos or not audios:
        raise SystemExit("No accessible DASH video/audio streams returned by Bilibili API")

    # Best accessible stream returned by API. Do not use cookies or paid/DRM bypass.
    video = sorted(videos, key=lambda x: (x.get("id", 0), x.get("bandwidth", 0)), reverse=True)[0]
    audio = sorted(audios, key=lambda x: x.get("bandwidth", 0), reverse=True)[0]
    meta.update({
        "quality": data.get("quality"),
        "accept_description": data.get("accept_description"),
        "selected_video": {k: video.get(k) for k in ["id", "bandwidth", "codecs"]},
        "selected_audio": {k: audio.get(k) for k in ["id", "bandwidth", "codecs"]},
    })
    (outdir / "metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    output = outdir / f"{bvid}.mp4"
    headers = f"Referer: {referer}\r\nUser-Agent: {UA}\r\n"
    cmd = [
        "ffmpeg", "-y",
        "-headers", headers, "-i", video["baseUrl"],
        "-headers", headers, "-i", audio["baseUrl"],
        "-map", "0:v:0", "-map", "1:a:0",
        "-c", "copy",
        "-movflags", "+faststart",
        str(output),
    ]
    subprocess.run(cmd, check=True)
    print(json.dumps({"output": str(output), "metadata": meta}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
