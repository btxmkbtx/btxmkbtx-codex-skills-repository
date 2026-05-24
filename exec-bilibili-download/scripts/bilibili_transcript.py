#!/usr/bin/env python3
"""Fetch Bilibili official subtitles; optionally prepare audio for ASR fallback.

Usage:
  python3 scripts/bilibili_transcript.py URL_OR_BVID --out outputs/bilibili_transcripts/BVxxxx --download-audio
"""
from __future__ import annotations
import argparse, json, os, re, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124 Safari/537.36"

def req_json(url: str, referer: str | None = None):
    headers = {"User-Agent": UA}
    if referer:
        headers["Referer"] = referer
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)

def extract_bvid(s: str) -> str:
    m = re.search(r"BV[0-9A-Za-z]+", s)
    if not m:
        raise SystemExit("No BV id found in input")
    return m.group(0)

def subtitle_to_txt(sub_json: dict) -> str:
    lines=[]
    for item in sub_json.get("body", []):
        text=(item.get("content") or "").strip()
        if text:
            lines.append(text)
    return "\n".join(lines)+("\n" if lines else "")

def subtitle_to_srt(sub_json: dict) -> str:
    def fmt(t):
        ms=int(round(float(t)*1000)); h=ms//3600000; ms%=3600000; m=ms//60000; ms%=60000; s=ms//1000; ms%=1000
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    out=[]
    for i,item in enumerate(sub_json.get("body", []),1):
        out += [str(i), f"{fmt(item.get('from',0))} --> {fmt(item.get('to',0))}", (item.get("content") or "").strip(), ""]
    return "\n".join(out)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("url_or_bvid")
    ap.add_argument("--out", default=None)
    ap.add_argument("--download-audio", action="store_true")
    args=ap.parse_args()

    bvid=extract_bvid(args.url_or_bvid)
    referer=f"https://www.bilibili.com/video/{bvid}/"
    outdir=Path(args.out or f"outputs/bilibili_transcripts/{bvid}")
    outdir.mkdir(parents=True, exist_ok=True)

    view=req_json(f"https://api.bilibili.com/x/web-interface/view?bvid={bvid}", referer)
    if view.get("code") != 0:
        raise SystemExit(f"view API failed: {view}")
    data=view["data"]
    page=data["pages"][0]
    cid=page["cid"]
    meta={"bvid":bvid,"aid":data.get("aid"),"cid":cid,"title":data.get("title"),"part":page.get("part")}
    (outdir/"metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    player=req_json(f"https://api.bilibili.com/x/player/wbi/v2?bvid={bvid}&cid={cid}", referer)
    (outdir/"player.json").write_text(json.dumps(player, ensure_ascii=False, indent=2), encoding="utf-8")
    subtitles=((player.get("data") or {}).get("subtitle") or {}).get("subtitles") or []

    downloaded=[]
    for sub in subtitles:
        url=sub.get("subtitle_url") or sub.get("url")
        if not url: continue
        if url.startswith("//"): url="https:"+url
        sj=req_json(url, referer)
        lan=sub.get("lan") or "subtitle"
        (outdir/f"{lan}.json").write_text(json.dumps(sj, ensure_ascii=False, indent=2), encoding="utf-8")
        (outdir/f"{lan}.txt").write_text(subtitle_to_txt(sj), encoding="utf-8")
        (outdir/f"{lan}.srt").write_text(subtitle_to_srt(sj), encoding="utf-8")
        downloaded.append({"lan":lan,"txt":str(outdir/f'{lan}.txt'),"srt":str(outdir/f'{lan}.srt')})

    audio_path=None
    if args.download_audio and not downloaded:
        play=req_json(f"https://api.bilibili.com/x/player/playurl?bvid={bvid}&cid={cid}&fnval=16&fourk=1", referer)
        audios=(((play.get("data") or {}).get("dash") or {}).get("audio") or [])
        if audios:
            audio_url=sorted(audios, key=lambda x: x.get("bandwidth",0), reverse=True)[0].get("baseUrl")
            audio_path=outdir/"audio.m4a"
            cmd=["ffmpeg","-y","-headers",f"Referer: {referer}\r\nUser-Agent: {UA}\r\n","-i",audio_url,"-vn","-acodec","copy",str(audio_path)]
            subprocess.run(cmd, check=True)
            # ASR-friendly wav
            wav=outdir/"audio.wav"
            subprocess.run(["ffmpeg","-y","-i",str(audio_path),"-ar","16000","-ac","1",str(wav)], check=True)
            audio_path=wav

    print(json.dumps({"metadata":meta,"official_subtitles":downloaded,"need_login_subtitle":(player.get("data") or {}).get("need_login_subtitle"),"audio_for_asr":str(audio_path) if audio_path else None,"outdir":str(outdir)}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
