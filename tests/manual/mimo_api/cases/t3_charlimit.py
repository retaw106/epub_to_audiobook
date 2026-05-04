"""T3 字符限制 —— 快速确认单次请求字符上限。"""
from __future__ import annotations

import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mimo_client import call_via_requests

BASE_ZH = "今天天气真不错，我们去公园走走吧。"


def make_text(length: int) -> str:
    repeat = (length // len(BASE_ZH)) + 1
    return (BASE_ZH * repeat)[:length]


def probe(text: str, timeout: float = 180.0) -> tuple[bool, float, str]:
    r = call_via_requests(text=text, timeout=timeout)
    return r.ok, r.elapsed, (r.error or "")[:120]


def main():
    print("=== T3 字符限制 ===")
    print("  策略: 已知 L_max≈8000，用 3 个点快速确认\n")

    # 已知区间：8000 OK, 12000 FAIL（token 超限）
    # 快速确认：4000（安全）、8000（边界）、10000（超限）
    probes = [4000, 8000, 10000]
    results: list[dict] = []
    l_pass = 0

    for length in probes:
        text = make_text(length)
        ok, elapsed, err = probe(text)
        tag = "OK" if ok else "FAIL"
        results.append({"L": length, "tag": tag, "elapsed": elapsed, "error": err})
        print(f"  L={length:>5}  {tag}  {elapsed:.1f}s  {err[:80]}")
        if ok:
            l_pass = length
        time.sleep(1)

    safe_max = math.floor(l_pass * 0.85)
    print(f"\n  结论: L_max≈{l_pass}, 推荐 max_chars={safe_max}")

    # 写结果
    results_dir = os.path.join(os.path.dirname(__file__), "..", "results")
    os.makedirs(results_dir, exist_ok=True)
    path = os.path.join(results_dir, "t3_results.md")
    lines = [
        "# T3 字符限制测试结果\n",
        "| L | 状态 | 耗时(s) | 错误 |",
        "|---|------|---------|------|",
    ]
    for r in results:
        lines.append(f"| {r['L']} | {r['tag']} | {r['elapsed']:.1f} | {r['error'][:60]} |")
    lines.append(f"\n- L_max ≈ {l_pass}")
    lines.append(f"- 推荐 max_chars = {safe_max}\n")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"  结果已写入: {path}")


if __name__ == "__main__":
    main()
