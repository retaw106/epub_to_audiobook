"""T7 限速测试 —— 精简版，仅测试基本限流感知和错误响应结构。"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import requests as req

from mimo_client import call_via_requests, DEFAULT_BASE_URL


def t7_1():
    """T7.1 基本限流感知：连续 5 次快速调用，间隔 0.5 秒。"""
    print("\n--- T7.1 基本限流感知 ---")
    success = 0
    first_fail_at = None
    last_status = None
    start_ts = time.time()

    for i in range(5):
        r = call_via_requests(text="你好。")
        if r.ok:
            success += 1
            print(f"  [{i+1}] OK elapsed={r.elapsed:.2f}s")
        else:
            if first_fail_at is None:
                first_fail_at = time.time() - start_ts
            last_status = r.status
            print(f"  [{i+1}] FAIL status={r.status} err={(r.error or '')[:160]}")
        time.sleep(0.5)

    print(f"  结果: {success}/5 成功")
    print(f"  首次限流: {'-' if first_fail_at is None else f'+{first_fail_at:.1f}s'}")
    print(f"  判定标准: 5 次全部成功或仅末尾失败视为合理")


def t7_2():
    """T7.2 大文本配额：连续 3 段 max_chars 文本。"""
    print("\n--- T7.2 大文本配额 ---")
    from t6_perf import make_text
    text = make_text(9668)  # max_chars
    success = 0
    for i in range(3):
        r = call_via_requests(text=text)
        if r.ok:
            success += 1
            print(f"  [{i+1}] OK elapsed={r.elapsed:.2f}s")
        else:
            print(f"  [{i+1}] FAIL status={r.status} err={(r.error or '')[:160]}")
    print(f"  结果: {success}/3 成功")


def t7_3():
    """T7.3 错误响应结构：故意构造错误请求。"""
    print("\n--- T7.3 错误响应结构 ---")
    cases = [
        ("bad_model",     {"model": "not-exist", "messages": [{"role": "assistant", "content": "x"}], "audio": {"format": "wav", "voice": "mimo_default"}}),
        ("bad_voice",     {"model": "mimo-v2.5-tts", "messages": [{"role": "assistant", "content": "x"}], "audio": {"format": "wav", "voice": "NOPE"}}),
        ("missing_audio", {"model": "mimo-v2.5-tts", "messages": [{"role": "assistant", "content": "x"}]}),
        ("empty_text",    {"model": "mimo-v2.5-tts", "messages": [{"role": "assistant", "content": ""}], "audio": {"format": "wav", "voice": "mimo_default"}}),
    ]

    api_key = os.environ.get("MIMO_API_KEY", "")

    for name, payload in cases:
        resp = req.post(
            f"{DEFAULT_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json=payload,
            timeout=60,
        )
        print(f"  {name:14s} status={resp.status_code} body={resp.text[:240]}")


def main():
    t7_1()
    t7_2()
    t7_3()


if __name__ == "__main__":
    main()
