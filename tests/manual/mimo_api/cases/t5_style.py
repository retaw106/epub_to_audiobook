"""T5 风格控制测试 —— 验证 <style> 标签和行内音频标签的效果。"""
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mimo_client import call_via_requests

OUT = Path(__file__).parent.parent / "samples" / "t5"
OUT.mkdir(parents=True, exist_ok=True)

CASES = [
    ("baseline",      "今天天气真不错。"),
    ("happy",         "<style>开心 明亮</style>今天天气真不错。"),
    ("sad",           "<style>悲伤 低沉</style>今天天气真不错。"),
    ("dongbei",       "<style>东北话</style>今天天气真不错。"),
    ("whisper_style", "<style>悄悄话</style>今天天气真不错。"),
    ("inline_tags",   "（小声）哎呀，（叹气）领带歪没歪？"),
    ("mixed",         "<style>温柔讲述风</style>（紧张，深呼吸）冷静，冷静。"),
    ("multi_style",   "<style>开心 东北话 变快</style>今天天气真不错。"),
]


def main():
    for name, text in CASES:
        r = call_via_requests(text=text)
        if r.ok:
            (OUT / f"{name}.wav").write_bytes(r.audio_bytes)
            print(f"  {name:14s} OK   size={len(r.audio_bytes)} elapsed={r.elapsed:.2f}s")
        else:
            print(f"  {name:14s} FAIL status={r.status} err={(r.error or '')[:160]}")
    print(f"\n音频已保存到 {OUT}")
    print("请人工试听 samples/t5/ 下文件，给出 1-5 分主观评分（1=无差异，5=差异显著）。")


if __name__ == "__main__":
    main()
