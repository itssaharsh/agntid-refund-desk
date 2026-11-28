"""Build the demo video from slides.json: HTML slides -> PNG (headless Chromium), narration -> speech
(edge-tts, a synthetic voice), ffmpeg -> MP4 with burned-in captions file alongside.

usage: python video/build.py            # writes video/out/demo.mp4 and video/out/captions.srt
Every number on a slide is read from results/ by video/slides.py; none is typed in here.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE / "work"
OUT = HERE / "out"
VOICE = "en-IN-NeerjaNeural"
W, H = 1920, 1080
CHROME = os.path.expanduser("~/.cache/ms-playwright/chromium-1254/chrome-linux64/chrome")

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;background:#fbfaf7;color:#16181d;font-family:'Inter','DejaVu Sans',sans-serif}
body{padding:72px 96px;display:flex;flex-direction:column}
.kicker{font-size:26px;letter-spacing:.12em;text-transform:uppercase;color:#6b7280;font-weight:600;margin-bottom:18px}
h1{font-size:68px;line-height:1.08;font-weight:700;letter-spacing:-.02em;max-width:1500px}
h2{font-size:50px;line-height:1.12;font-weight:700;letter-spacing:-.015em;margin-bottom:26px}
p,li{font-size:32px;line-height:1.42;color:#2b2f38}
.sub{font-size:34px;color:#4b5563;margin-top:22px;max-width:1500px;line-height:1.35}
.row{display:flex;gap:36px;margin-top:34px;align-items:stretch}
.card{flex:1;background:#fff;border:2px solid #e5e2da;border-radius:18px;padding:30px 34px}
.card h3{font-size:25px;letter-spacing:.08em;text-transform:uppercase;color:#6b7280;margin-bottom:12px}
.big{font-size:88px;font-weight:700;letter-spacing:-.03em;line-height:1}
.deny{color:#b42318}.allow{color:#067647}.warn{color:#b54708}
.pill{display:inline-block;font-size:26px;font-weight:700;border-radius:999px;padding:6px 20px;letter-spacing:.04em}
.pill.deny{background:#fee4e2}.pill.allow{background:#d1fadf}.pill.warn{background:#fef0c7}
table{border-collapse:collapse;width:100%;margin-top:20px;font-size:27px}
th{text-align:left;font-size:21px;letter-spacing:.08em;text-transform:uppercase;color:#6b7280;padding:10px 14px;border-bottom:2px solid #d6d3cb}
td{padding:13px 14px;border-bottom:1px solid #e7e4dc;vertical-align:top;line-height:1.3}
code,.mono{font-family:'JetBrains Mono','DejaVu Sans Mono',monospace;font-size:.9em}
.foot{margin-top:auto;font-size:22px;color:#8a8f98;display:flex;justify-content:space-between}
.quote{font-size:30px;background:#fff;border-left:8px solid #16181d;padding:18px 26px;border-radius:6px;margin-top:14px;line-height:1.35}
.small{font-size:25px;color:#5b616b}
img.shot{max-width:100%;border:2px solid #e5e2da;border-radius:12px;margin-top:18px}
"""


def page(body: str, foot: str) -> str:
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}"
            f"<div class='foot'><span>{foot}</span><span>AgntID Agent Security Challenge · 28 Nov 2026 · synthetic data, own account</span></div></body></html>")


async def render(slides: list[dict]) -> None:
    from playwright.async_api import async_playwright
    env_lib = os.path.expanduser("~/.local/lib/agntid-chrome-libs")
    os.environ["LD_LIBRARY_PATH"] = env_lib + ":" + os.environ.get("LD_LIBRARY_PATH", "")
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, headless=True)
        pg = await b.new_page(viewport={"width": W, "height": H})
        for i, s in enumerate(slides):
            f = WORK / f"s{i:02d}.html"
            f.write_text(page(s["html"], s.get("foot", "")))
            await pg.goto(f"file://{f}")
            await pg.wait_for_timeout(150)
            await pg.screenshot(path=str(WORK / f"s{i:02d}.png"))
        await b.close()


def dur(path: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).decode())


def display(text: str) -> str:
    """Captions use the written forms; the narration spells some words out for the voice."""
    for spoken, written in (("Agent ID's", "AgntID's"), ("Agent ID", "AgntID"), ("S D K", "SDK"), ("read me", "README"),
                            ("T three zero zero two", "T-3002"), ("purge false", "purge=false"),
                            ("twelve thousand nine hundred ninety-nine rupees", "INR 12,999"), ("twelve thousand nine hundred ninety-nine", "INR 12,999"),
                            ("four thousand three hundred thirty-three rupees", "INR 4,333"), ("five thousand rupees", "INR 5,000")):
        text = text.replace(spoken, written)
    return text


def ts(t: float) -> str:
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"


def main() -> None:
    sys.path.insert(0, str(HERE))
    from slides import slides  # noqa: E402
    WORK.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
    S = slides()
    asyncio.run(render(S))
    segs, srt, t = [], [], 0.0
    for i, s in enumerate(S):
        mp3 = WORK / f"s{i:02d}.mp3"
        txt = WORK / f"s{i:02d}.txt"
        if not mp3.exists() or not txt.exists() or txt.read_text() != s["say"]:
            subprocess.run([os.path.expanduser("~/.local/bin/edge-tts"), "--voice", VOICE, "--rate=+11%", "--text", s["say"], "--write-media", str(mp3)], check=True, capture_output=True)
            txt.write_text(s["say"])
        d = dur(mp3) + s.get("pad", 0.45)
        seg = WORK / f"s{i:02d}.mp4"
        clip = s.get("clip")
        if clip:   # a screen recording plays inside the slide's placeholder box, then holds its last frame
            d = max(d, dur(Path(clip["path"])) + 0.6)
            fc = (f"[1:v]scale={clip['w']}:{clip['h']},tpad=stop_mode=clone:stop_duration=60[c];"
                  f"[0:v][c]overlay={clip['x']}:{clip['y']}:shortest=0,format=yuv420p[v]")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", str(WORK / f"s{i:02d}.png"), "-i", clip["path"], "-i", str(mp3),
                            "-filter_complex", fc, "-map", "[v]", "-map", "2:a", "-t", f"{d:.3f}", "-af", "apad", "-r", "30",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", str(seg)], check=True)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", str(WORK / f"s{i:02d}.png"), "-i", str(mp3),
                            "-t", f"{d:.3f}", "-af", "apad", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", str(seg)], check=True)
        segs.append(seg)
        sentences = [x.strip() for x in re.split(r"(?<=[.?!:;])\s+", s["say"]) if x.strip()]
        total = sum(len(x) for x in sentences)
        at = t
        for x in sentences:   # each sentence gets a share of the narration time in proportion to its length
            span = (d - s.get("pad", 0.45)) * len(x) / total
            srt.append(f"{len(srt) + 1}\n{ts(at)} --> {ts(at + span - 0.05)}\n{display(x)}\n")
            at += span
        t += d
    (WORK / "list.txt").write_text("".join(f"file '{s}'\n" for s in segs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(WORK / "list.txt"), "-c", "copy", str(WORK / "joined.mp4")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(WORK / "joined.mp4"), "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-movflags", "+faststart", str(OUT / "demo.mp4")], check=True)
    (OUT / "captions.srt").write_text("\n".join(srt))
    docs = HERE.parent / "docs"   # the public video page serves a copy
    if docs.is_dir():
        import shutil
        shutil.copy(OUT / "demo.mp4", docs / "demo.mp4")
        vtt = ["WEBVTT", ""]
        for block in "\n".join(srt).strip().split("\n\n"):
            lines = block.split("\n")
            vtt += [lines[1].replace(",", "."), " ".join(lines[2:]), ""]
        (docs / "captions.vtt").write_text("\n".join(vtt))
    print(f"{len(S)} slides, {t:.1f} s ({int(t // 60)}:{int(t % 60):02d}) -> {OUT / 'demo.mp4'}")
    json.dump([{"slide": i, "seconds": round(dur(WORK / f's{i:02d}.mp3'), 1), "say": s["say"]} for i, s in enumerate(S)], open(WORK / "timing.json", "w"), indent=1)


if __name__ == "__main__":
    main()
