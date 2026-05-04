"""T4 音色验证 —— 验证 V2.5 合法音色和多语言支持。"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mimo_client import call_via_requests

# V2.5 合法音色（由 API 错误响应确认）
VOICES = [
    "mimo_default",
    "冰糖",
    "茉莉",
    "苏打",
    "白桦",
    "Mia",
    "Chloe",
    "Milo",
    "Dean",
]

TEXT_ZH = "你好，这是一段中文测试。"
TEXT_EN = "Hello, this is an English test."
TEXT_JA = "こんにちは、これは日本語のテストです。"


def main():
    print("=== T4.1 预置音色冒烟 ===")
    pass_count = 0
    for voice in VOICES:
        r = call_via_requests(text=TEXT_ZH, voice=voice, audio_format="wav")
        size = len(r.audio_bytes) if r.audio_bytes else 0
        tag = "PASS" if r.ok else "FAIL"
        print(f"  [{tag}] {voice}: elapsed={r.elapsed:.2f}s size={size} err={r.error}")
        if r.ok:
            pass_count += 1
        time.sleep(0.5)
    print(f"  小结: {pass_count}/{len(VOICES)} 通过")

    print("\n=== T4.2 mimo_default 多语言 ===")
    for lang, text in [("zh", TEXT_ZH), ("en", TEXT_EN), ("ja", TEXT_JA)]:
        r = call_via_requests(text=text, voice="mimo_default", audio_format="wav")
        size = len(r.audio_bytes) if r.audio_bytes else 0
        tag = "PASS" if r.ok else "FAIL"
        print(f"  [{tag}] mimo_default + {lang}: elapsed={r.elapsed:.2f}s size={size} err={r.error}")
        time.sleep(0.5)


if __name__ == "__main__":
    main()
