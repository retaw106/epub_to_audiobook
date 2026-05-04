"""T2 音频格式 —— 验证 wav/mp3 可用，确认不支持的格式返回错误。"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pathlib import Path
from mimo_client import call_via_requests, detect_format

OUT = Path(__file__).parent.parent / "samples" / "t2"
OUT.mkdir(parents=True, exist_ok=True)

TEXT = "今天天气真不错，我们去公园走走吧。"


def main():
    print("=== T2 音频格式 ===")

    # 已确认可用：wav, mp3, pcm16
    # 已确认不可用：aac, flac, opus, ogg
    supported = ["wav", "mp3"]
    unsupported = ["aac", "flac", "opus", "ogg"]

    results: list[dict] = []

    for fmt in supported:
        start = time.perf_counter()
        r = call_via_requests(text=TEXT, audio_format=fmt)
        elapsed = time.perf_counter() - start

        if r.ok and r.audio_bytes:
            detected = detect_format(r.audio_bytes)
            size = len(r.audio_bytes)
            (OUT / f"{fmt}.bin").write_bytes(r.audio_bytes)
            results.append({"format": fmt, "status": "PASS", "size": size, "elapsed": elapsed})
            print(f"  {fmt:>4s}: PASS  size={size}  elapsed={elapsed:.2f}s")
        else:
            results.append({"format": fmt, "status": "FAIL", "size": 0, "elapsed": elapsed})
            print(f"  {fmt:>4s}: FAIL  status={r.status}  err={r.error}")

    # 快速确认不支持的格式返回 400
    for fmt in unsupported:
        start = time.perf_counter()
        r = call_via_requests(text=TEXT, audio_format=fmt)
        elapsed = time.perf_counter() - start
        tag = "FAIL (expected)" if r.status == 400 else f"UNEXPECTED {r.status}"
        results.append({"format": fmt, "status": tag, "size": 0, "elapsed": elapsed})
        print(f"  {fmt:>4s}: {tag}  elapsed={elapsed:.2f}s")

    print(f"\n可用格式: wav, mp3")


if __name__ == "__main__":
    main()
