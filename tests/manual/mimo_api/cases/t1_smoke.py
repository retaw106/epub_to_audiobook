"""T1 基础连通性 —— 最小冒烟测试，确认 API 可用。"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mimo_client import call_via_requests, detect_format


def main():
    print("=== T1 基础连通性 ===")
    r = call_via_requests(text="你好，世界。这是一个连通性测试。")
    size = len(r.audio_bytes) if r.audio_bytes else 0
    fmt = detect_format(r.audio_bytes) if r.audio_bytes else "-"
    print(f"  ok={r.ok} status={r.status} elapsed={r.elapsed:.2f}s "
          f"size={size} fmt={fmt} err={r.error}")

    if r.ok:
        print("  结论: API 可用")
    else:
        print("  结论: API 不可用，请检查 MIMO_API_KEY 和网络")


if __name__ == "__main__":
    main()
