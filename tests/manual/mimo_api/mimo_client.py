"""共享请求工具 —— 同时提供 SDK 与 requests 两种调用方式。"""
from __future__ import annotations

import base64
import os
import time
from dataclasses import dataclass
from typing import Any

import requests

DEFAULT_BASE_URL = os.environ.get("MIMO_BASE_URL", "https://token-plan-cn.xiaomimimo.com/v1")
DEFAULT_MODEL = "mimo-v2.5-tts"


@dataclass
class MiMoResponse:
    ok: bool
    status: int
    elapsed: float          # 秒
    audio_bytes: bytes | None
    error: str | None
    raw: dict[str, Any] | None


def _api_key() -> str:
    key = os.environ.get("MIMO_API_KEY")
    if not key:
        raise RuntimeError("MIMO_API_KEY 未设置")
    return key


def call_via_requests(
    *,
    text: str,
    voice: str = "mimo_default",
    audio_format: str = "wav",
    model: str = DEFAULT_MODEL,
    user_prompt: str | None = "请朗读以下文本。",
    timeout: float = 120.0,
) -> MiMoResponse:
    """直接用 requests 调用 Chat Completions。"""
    messages = []
    if user_prompt:
        messages.append({"role": "user", "content": user_prompt})
    messages.append({"role": "assistant", "content": text})

    payload = {
        "model": model,
        "messages": messages,
        "audio": {"format": audio_format, "voice": voice},
    }
    headers = {
        "Authorization": f"Bearer {_api_key()}",
        "Content-Type": "application/json",
    }

    start = time.perf_counter()
    try:
        resp = requests.post(
            f"{DEFAULT_BASE_URL}/chat/completions",
            headers=headers,
            json=payload,
            timeout=timeout,
        )
        elapsed = time.perf_counter() - start
    except Exception as exc:
        return MiMoResponse(False, 0, time.perf_counter() - start, None, str(exc), None)

    if resp.status_code != 200:
        return MiMoResponse(False, resp.status_code, elapsed, None, resp.text[:500], None)

    try:
        body = resp.json()
        b64 = body["choices"][0]["message"]["audio"]["data"]
        audio = base64.b64decode(b64)
        return MiMoResponse(True, 200, elapsed, audio, None, body)
    except Exception as exc:
        return MiMoResponse(False, 200, elapsed, None, f"parse: {exc}", None)


def call_via_openai_sdk(
    *,
    text: str,
    voice: str = "mimo_default",
    audio_format: str = "wav",
    model: str = DEFAULT_MODEL,
    user_prompt: str | None = "请朗读以下文本。",
) -> MiMoResponse:
    """通过 OpenAI SDK 调用，验证 base_url 兼容性。"""
    from openai import OpenAI

    client = OpenAI(api_key=_api_key(), base_url=DEFAULT_BASE_URL, max_retries=0)
    messages = []
    if user_prompt:
        messages.append({"role": "user", "content": user_prompt})
    messages.append({"role": "assistant", "content": text})

    start = time.perf_counter()
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            extra_body={"audio": {"format": audio_format, "voice": voice}},
        )
        elapsed = time.perf_counter() - start
    except Exception as exc:
        return MiMoResponse(False, 0, time.perf_counter() - start, None, str(exc), None)

    try:
        msg = resp.choices[0].message
        # 不同 SDK 版本可能把字段放在 model_extra
        audio_field = getattr(msg, "audio", None) or getattr(msg, "model_extra", {}).get("audio")
        if audio_field is None:
            return MiMoResponse(False, 200, elapsed, None, "SDK 未暴露 audio 字段", None)
        b64 = audio_field["data"] if isinstance(audio_field, dict) else audio_field.data
        audio = base64.b64decode(b64)
        return MiMoResponse(True, 200, elapsed, audio, None, resp.model_dump())
    except Exception as exc:
        return MiMoResponse(False, 200, elapsed, None, f"parse: {exc}", None)


def detect_format(audio: bytes) -> str:
    """根据魔数判断音频实际格式，返回 wav/mp3/pcm/unknown。"""
    if len(audio) < 4:
        return "unknown"
    head = audio[:4]
    if head[:4] == b"RIFF":
        return "wav"
    if head[:3] == b"ID3":
        return "mp3"
    if head[0] == 0xFF and (head[1] & 0xE0) == 0xE0:
        return "mp3"
    if head[:4] == b"OggS":
        return "ogg"
    if head[:4] == b"fLaC":
        return "flac"
    return "pcm-or-unknown"
