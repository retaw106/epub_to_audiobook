"""T6 性能测试 —— 精简版，仅测试关键长度和并发能力。"""
import os
import sys
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from pydub import AudioSegment

from mimo_client import call_via_requests

# T6.1: 测试 500 和推荐 max_chars 两个关键点
LENGTHS = [500, 9668]  # 第二档为 T3 推荐的 max_chars
TRIALS = 2


def make_text(L: int) -> str:
    base = "今天天气真不错，我们去公园走走吧。"
    return (base * ((L // len(base)) + 1))[:L]


def audio_seconds(audio: bytes) -> float:
    try:
        seg = AudioSegment.from_file(BytesIO(audio))
        return len(seg) / 1000.0
    except Exception:
        return -1.0


def t6_1():
    print("\n--- T6.1 关键长度耗时 ---")
    print(f"{'L':>5} {'mean(s)':>9} {'audio(s)':>9} {'RTF':>6}")
    for L in LENGTHS:
        text = make_text(L)
        elapsed_list = []
        audio_secs = -1.0
        for _ in range(TRIALS):
            r = call_via_requests(text=text)
            if r.ok:
                elapsed_list.append(r.elapsed)
                audio_secs = audio_seconds(r.audio_bytes)
        if not elapsed_list:
            print(f"{L:>5d} ALL FAIL")
            continue
        mean = statistics.mean(elapsed_list)
        rtf = mean / audio_secs if audio_secs > 0 else float("nan")
        print(f"{L:>5d} {mean:>9.2f} {audio_secs:>9.2f} {rtf:>6.2f}")
    print("判定标准: RTF < 2 视为满足需求")


def t6_2():
    print("\n--- T6.2 基本并发能力 ---")
    text = make_text(500)
    for c in [2, 4]:
        with ThreadPoolExecutor(max_workers=c) as ex:
            futs = [ex.submit(call_via_requests, text=text) for _ in range(c)]
            results = [f.result() for f in as_completed(futs)]
        ok_count = sum(1 for r in results if r.ok)
        mean = statistics.mean([r.elapsed for r in results if r.ok]) if ok_count else -1
        print(f"  concurrency={c} success={ok_count}/{len(results)} mean={mean:.2f}s")
    print("判定标准: 成功率 > 90% 视为满足需求")


def main():
    t6_1()
    t6_2()


if __name__ == "__main__":
    main()
