#!/usr/bin/env python3
"""DeepSeek TTS 逐句配音 + 精确句级时间轴（MiniMax 余额不足时的替代管线）。

用法:
  source ~/.bash_env
  python3 scripts/deepseek_tts_build.py content/<日期>-<主题>/shipinhao [--voice tide] [--gap 0.30]

产物（与 MiniMax 管线同约定，build/scenes/timeline 无需改动）:
  tts/s1.wav..sN.wav        逐段配音（句间 gap 静音拼成）
  tts/sentence-boundaries.json  每段 clips（id/start/end/text），时间戳 = 逐句合成拼接的精确值
  tts.txt 每行一段（含 (breath) / <#0.5#> 标签，标签不进语音）

每句单独调 https://api.deepseek.com/v1/tools/tts（voice_id: tide 男声 / stella 女声），
首尾静音按幅度阈值裁剪，句间固定 gap 秒静音 → 无 ASR 猜测、字幕与语音逐句严格对齐。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import time
import wave
from pathlib import Path

import numpy as np
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tts_sb_create import clean, split_clips  # noqa: E402

API = "https://api.deepseek.com/v1/tools/tts"
SR = 24000


def api_key() -> str:
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if key:
        return key
    for env_file in [Path.home() / ".bash_env", Path.home() / ".env"]:
        if env_file.exists():
            m = re.search(r'DEEPSEEK_API_KEY="?([^"\n]+)"?', env_file.read_text())
            if m:
                return m.group(1).strip()
    raise SystemExit("DEEPSEEK_API_KEY 未找到（先 source ~/.bash_env）")


def synth(text: str, voice: str, key: str, timeout: int = 180) -> np.ndarray:
    for attempt in range(4):
        try:
            r = requests.post(
                API,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={"text": text, "voice_id": voice, "format": "wav"},
                timeout=timeout,
            )
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code} {r.text[:200]}")
            with wave.open(io.BytesIO(r.content), "rb") as w:
                assert w.getframerate() == SR and w.getnchannels() == 1
                data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
            if data.size == 0:
                raise RuntimeError("empty audio")
            return data
        except Exception as e:  # noqa: BLE001
            if attempt == 3:
                raise SystemExit(f"TTS 失败「{text[:20]}」: {e}")
            time.sleep(1.5 * (attempt + 1))
    raise AssertionError


def trim(data: np.ndarray, thresh: int = 420, pad_ms: int = 40) -> np.ndarray:
    """裁掉首尾静音，保留 pad 余量（阈值 ≈ -38dB）。"""
    idx = np.where(np.abs(data.astype(np.int32)) > thresh)[0]
    if idx.size == 0:
        return data
    pad = int(SR * pad_ms / 1000)
    a = max(0, int(idx[0]) - pad)
    b = min(len(data), int(idx[-1]) + pad)
    return data[a:b]


def silence(sec: float) -> np.ndarray:
    return np.zeros(int(SR * sec), dtype=np.int16)


def write_wav(path: Path, data: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.astype(np.int16).tobytes())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("workdir")
    ap.add_argument("--voice", default="tide")
    ap.add_argument("--gap", type=float, default=0.30, help="句间静音秒")
    ap.add_argument("--tail", type=float, default=0.15, help="段尾静音秒")
    ap.add_argument("--smoke", action="store_true", help="只打印 clip 切分不合成")
    args = ap.parse_args()

    wd = Path(args.workdir)
    tts_dir = wd / "tts"
    lines = [ln for ln in (wd / "tts.txt").read_text(encoding="utf-8").strip().split("\n") if ln.strip()]
    key = api_key()
    gap = silence(args.gap)
    segments = []
    durations = {}
    for si, line in enumerate(lines, 1):
        seg_id = f"S{si}"
        seg_text = clean(line)
        clips_txt = split_clips(seg_text)
        joined = "".join(clips_txt)
        if joined != seg_text:
            # split_clips 只应按标点切分；若丢字直接报错
            raise SystemExit(f"{seg_id} clip 拼接 != 段文本\n{joined}\n{seg_text}")
        pieces, clips = [], []
        cursor_samp = 0
        for ci, ctext in enumerate(clips_txt, 1):
            if args.smoke:
                print(f"{seg_id}-c{ci:02d} {ctext}")
                continue
            audio = trim(synth(ctext, args.voice, key))
            start = cursor_samp / SR
            end = (cursor_samp + audio.size) / SR
            clips.append({"id": f"{seg_id}-c{ci:02d}", "start": round(start, 3),
                          "end": round(end, 3), "text": ctext})
            pieces.extend([audio, gap])
            cursor_samp += audio.size + gap.size
        if args.smoke:
            continue
        # 末 clip 的 end 对齐段时长（含段尾静音），与 MiniMax 管线 SB 约定一致
        pieces.append(silence(args.tail))
        seg_audio = np.concatenate(pieces)
        dur = round(seg_audio.size / SR, 3)
        clips[-1]["end"] = dur
        durations[seg_id] = dur
        write_wav(tts_dir / f"s{si}.wav", seg_audio)
        segments.append({"id": seg_id, "duration": dur, "clips": clips})
        print(f"{seg_id}: {dur:.2f}s, {len(clips)} clips", file=sys.stderr)
    if args.smoke:
        return
    out = tts_dir / "sentence-boundaries.json"
    out.write_text(json.dumps({"source": "tts.txt", "segments": segments},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print("VOICE_DUR =", json.dumps(durations, ensure_ascii=False))
    print("total =", round(sum(durations.values()), 2), "s →", out, file=sys.stderr)
    for seg in segments:
        for c in seg["clips"]:
            print(f"  {c['id']} {c['start']:6.2f}-{c['end']:6.2f} {c['text']}")


if __name__ == "__main__":
    main()
