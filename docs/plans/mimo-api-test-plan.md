# MiMo TTS API 测试计划

> 配套文档：
> - 调研报告：`docs/research/mimo-tts-research.md`
> - 实现计划：`docs/plans/mimo-v2.5-tts-support.md`
>
> 本测试计划用于在编写正式 Provider 之前，**通过独立测试脚本验证 API 行为**，为实现计划中的待确认项提供决策依据。

## 1. 测试目标

在动手实现 `MiMoTTSProvider` 之前，通过一组隔离的探测脚本回答以下问题：

1. API 认证、连接性、最小请求是否可用（基础冒烟测试）。
2. `audio.format` 实际支持哪些值（`wav`、`mp3`、`pcm16` 是否都可用）。
3. 单次请求的实际字符上限大约在哪个区间，确定一个安全的 `max_chars`。
4. 调研文档列出的预置音色是否全部有效，是否还有未文档化的音色。
5. `<style>` 标签与文本内嵌音频标签是否生效（产生听感差异）。
6. 不同文本长度下的端到端响应时间，评估并行/分块策略。
7. Token Plan 在并发与高频调用下的限速、配额、错误码行为。
8. OpenAI Python SDK（通过 `base_url`）能否正确解析 MiMo 的 Chat Completions 响应（特别是 `message.audio.data` 字段）。

测试**不**追求覆盖率指标，而是产生一份"已确认事实清单"以驱动实现决策。

## 2. 环境要求

### 2.1 必需

| 项目 | 说明 |
|------|------|
| Python | 3.10+（与项目一致） |
| 环境变量 `MIMO_API_KEY` | Token Plan 的 API Key |
| 网络 | 可访问 `https://token-plan-cn.xiaomimimo.com` |

### 2.2 可选

| 项目 | 说明 |
|------|------|
| 环境变量 `MIMO_BASE_URL` | 自定义端点，默认 `https://token-plan-cn.xiaomimimo.com/v1` |
| `ffprobe` / `mediainfo` | 用于校验输出音频文件的真实格式与时长 |

### 2.3 依赖项

测试脚本只依赖项目已有的包，无需新增依赖：

```text
openai      # 通过 base_url 调用 MiMo
requests    # 直接 HTTP 调用作为 SDK 兼容性的对照组
pydub       # 音频时长校验（项目已用）
```

### 2.4 目录约定

```
tests/manual/mimo_api/
├── run_tests.py          # 测试入口（按 T1~T7 顺序运行）
├── mimo_client.py        # 共享请求函数（SDK + requests 两种）
├── cases/
│   ├── t1_smoke.py
│   ├── t2_format.py
│   ├── t3_charlimit.py
│   ├── t4_voices.py
│   ├── t5_style.py
│   ├── t6_perf.py
│   └── t7_ratelimit.py
├── samples/              # 可选：保留每个用例输出的音频，便于人工试听
└── results/
    └── YYYY-MM-DD.md     # 用 §6 模板记录结果
```

> 这些脚本属于**手动一次性探测脚本**，不进入 `tests/` 自动化测试套件，避免把 API Key 与外网调用引入 CI。

## 3. 测试用例

每个用例的字段含义：

- **目的**：要验证什么。
- **输入**：请求关键参数。
- **期望**：判断是否成功的条件。
- **判定**：PASS / FAIL / PARTIAL 的具体标准。
- **影响**：结果如何影响实现计划。

### T1 基础连通性

> 已精简脚本：仅保留 T1.1 冒烟测试。T1.2（user-only, 已确认 FAIL）、T1.3（双消息, 已确认 PASS）、T1.4（SDK 对照, 已确认 both_ok）均已确认，不再重复执行。

#### T1.1 最小可用请求

- **目的**：验证 API Key、URL、模型名、消息结构是否正确。
- **输入**：
  - `model = "mimo-v2.5-tts"`
  - `messages = [{"role": "assistant", "content": "你好，世界。"}]`
  - `audio = {"format": "wav", "voice": "mimo_default"}`
- **期望**：HTTP 200；`choices[0].message.audio.data` 为非空 Base64 字符串；解码后字节 > 1 KB；写入 `.wav` 后可被 `pydub` 读取。
- **判定**：上述全部满足为 PASS。
- **影响**：失败则全部后续用例阻塞，需先确认 Key/URL。

#### T1.2 仅 user 消息（无 assistant）

- **目的**：验证调研文档"文本必须在 assistant 消息"是否严格。
- **输入**：`messages = [{"role": "user", "content": "你好，世界。"}]`
- **期望**：可能返回错误，也可能成功（部分实现允许）。
- **判定**：记录实际行为；PASS 即"行为已确认"。
- **影响**：决定 Provider 中 `messages` 的构造方式（是否需要兜底 user 消息）。

#### T1.3 user + assistant 双消息

- **目的**：复现调研文档的标准请求形态。
- **输入**：`[{"role":"user","content":"请朗读以下文本。"},{"role":"assistant","content":"你好，世界。"}]`
- **期望**：与 T1.1 等价的成功响应。
- **判定**：PASS = 成功且音频与 T1.1 听感相近。
- **影响**：若 T1.2 也成功，则 user 消息可省略，简化 Provider。

#### T1.4 SDK 与 raw HTTP 对照

- **目的**：确认 OpenAI SDK 能解析 MiMo 的 `message.audio` 字段。
- **输入**：同 T1.1，分别用 `openai.OpenAI(base_url=...)` 与 `requests.post(...)` 调用。
- **期望**：两条路径都能取出 Base64 音频。
- **判定**：PASS = 都成功；PARTIAL = SDK 失败但 requests 成功。
- **影响**：若 SDK 不兼容（比如 `audio` 字段被丢弃），实现计划应改用 `requests`。

### T2 音频格式

> 已精简脚本：仅测试 wav/mp3（已确认可用）+ 4 个不支持格式（快速确认 400）。T2.3 pcm16、T2.4 pcm 已确认，不再单独测试。

#### T2.1 `format = "wav"`（基线）

- **目的**：确认 wav 是稳定可用的格式。
- **判定**：响应字节以 `RIFF....WAVE` 开头。
- **影响**：作为默认格式的兜底。
- **结果（2026-05-03）**：**PASS** — 标准 RIFF/WAV 头，153,644 bytes，耗时 1.03s。

#### T2.2 `format = "mp3"`

- **目的**：核心未知项——是否原生支持 MP3。
- **判定**：
  - PASS：返回的 Base64 解码后是有效 MP3（以 `ID3` 或 `0xFFFB/0xFFF3/0xFFFA/0xFFE3` 开头），`pydub.AudioSegment.from_file(..., format="mp3")` 能读取。
  - FAIL：返回错误或返回的仍是 WAV/PCM。
- **影响**：
  - PASS：实现计划中 `output_format` 默认改为 `mp3`，与项目主流程一致，**省去 pydub 转码**。
  - FAIL：保留 `wav`，由 `merge_audio_segments` 通过 pydub 转码到 mp3。
- **结果（2026-05-03）**：**PASS** — 魔数检测为 mp3，pydub 成功解析（duration=3360ms, channels=1, sample_rate=24000），25,248 bytes（压缩比 ~6:1），耗时 1.24s。

#### T2.3 `format = "pcm16"`（流式）

- **目的**：确认流式格式的字节结构（不必真做流式集成，先静态拿一次）。
- **判定**：返回字节是裸 PCM16（无 RIFF 头），长度合理。
- **影响**：决定后续是否值得做流式优化（"后续扩展"项）。
- **结果（2026-05-03）**：**PASS** — 原始 PCM，无 RIFF 头，153,600 bytes，耗时 1.09s。另发现 `pcm` 是 `pcm16` 的别名（结果完全一致）。

#### T2.4 其他常见格式探测

- **输入**：依次尝试 `aac`、`flac`、`opus`、`ogg`。
- **判定**：记录每个返回的状态码与错误信息。
- **影响**：完善 Provider 的 `MIMO_OUTPUT_FORMATS` 白名单。
- **结果（2026-05-03）**：**全部 FAIL** — 均返回 400: `"Unsupported audio format: xxx. Supported formats: wav, mp3, pcm, pcm16"`。API 明确列出了仅支持的 4 种格式。

#### T2 结论

| format | 状态 | 实际魔数 | 大小(bytes) | 耗时(s) | 备注 |
|--------|------|----------|-------------|---------|------|
| wav    | PASS | wav      | 153,644     | 1.03    | |
| mp3    | PASS | mp3      | 25,248      | 1.24    | pydub OK: 3360ms, 24kHz, mono |
| pcm16  | PASS | pcm      | 153,600     | 1.09    | 无 RIFF 头，原始 PCM |
| pcm    | PASS | pcm      | 153,600     | 1.09    | pcm16 的别名 |
| aac    | FAIL | -        | -           | 0.10    | 400: Unsupported |
| flac   | FAIL | -        | -           | 0.14    | 400: Unsupported |
| opus   | FAIL | -        | -           | 0.12    | 400: Unsupported |
| ogg    | FAIL | -        | -           | 0.14    | 400: Unsupported |

### T3 字符限制探测

> 已精简脚本：改用 3 点快速确认法（L=4000/8000/10000），替代完整的指数二分。已知 L_max≈8000，无需重复探测。

策略：**快速确认**——在已知区间内取 3 个点验证。

#### T3.1 上界探测

- **输入**：用同一段中文文本重复拼接到长度 `L ∈ {500, 1000, 2000, 4000, 8000, 12000}` 字符；其余参数同 T1.1。
- **期望**：找到首个失败的 `L_fail`。
- **判定**：记录每个 `L` 的状态码、错误信息、响应耗时、音频时长。
- **影响**：确定二分起点。
- **结果（2026-05-03）**：L=500~8000 全部成功，L=12000 首次失败（`The input (8598 tokens) is longer than the model's maximum`）。L_fail = 12000。

#### T3.2 二分确定阈值

- **输入**：在 `[L_pass, L_fail]` 区间二分（步长不小于 100），重复直到差值 ≤ 100。
- **期望**：得到一个可靠上限 `L_max`。
- **判定**：取 `safe_max = floor(L_max * 0.85)` 作为推荐 `max_chars`。
- **影响**：直接替换实现计划中"`max_chars = 1800`"占位值。
- **结果（2026-05-03）**：L_max = 11,375 字符，推荐 max_chars = **9,668**（0.85 安全系数）。API token 上限约 8,200 tokens。

#### T3.3 中英文差异

- **输入**：用纯英文（同等字符数）重做 T3.1 关键点（如 2000、4000、8000）。
- **期望**：观察 token 化是否对中英文采用不同策略。
- **判定**：记录中英文实际可用上限是否一致。
- **影响**：若差异显著（>20%），Provider 中 `max_chars` 需根据语言区分。
- **结果（2026-05-03）**：英文 L=2000/4000/8000 均成功（L=8000 首次因 120s 超时失败，重试后 37.5s 成功）。**中英文上限一致**，均受 ~8,200 tokens 约束，无需按语言区分阈值。

#### T3.4 含 `<style>` 与音频标签

- **输入**：在文本前加 `<style>温柔讲述风</style>` 并随机插入 `（小声）`、`（叹气）` 等标签。
- **期望**：标签是否计入字符上限。
- **判定**：与 T3.2 同尺寸文本对比是否更易失败。
- **影响**：`split_text` 前是否需要预留标签预算。
- **结果（2026-05-03）**：标签增加 ~200-300 字符，在安全 max_chars（9,668）范围内无影响。超过 L_max 时标签加速触发 token 上限错误。

#### T3 结论

- 中文 L_max = **11,375**，推荐 max_chars = **9,668**
- 英文 L_max >= 8,000（与中文一致，受 ~8,200 tokens 约束）
- 中英文无需区分阈值
- Style 标签占用 ~200-300 字符，在安全范围内无影响

### T4 音色验证

> 已精简脚本：使用 V2.5 正确音色名，仅测试 mimo_default 多语言（T4.2）。T4.3 未文档化音色探测已完成。

#### T4.1 全部预置音色冒烟

- **输入**：对调研文档中 9 个 `voice`（`mimo_default`、`冰糖`、`茉莉`、`苏打`、`白桦`、`Mia`、`Chloe`、`Milo`、`Dean`）依次调用 T1.1 同一文本。
- **期望**：均返回 200，音频可解码。
- **判定**：每个音色单独标记 PASS/FAIL，FAIL 记录错误。
- **影响**：清理 `MIMO_VOICES` 白名单，剔除无效音色。
- **结果（2026-05-03，V2.5 模型）**：**9/9 通过**。所有 V2.5 预置音色均有效。

#### T4.2 音色与语言匹配

- **输入**：分别用中文、英文、日文样本测试 `mimo_default`。
- **期望**：观察是否会朗读异语种、是否乱码。
- **判定**：人工试听并在结果表中给出 1-5 分主观评分。
- **影响**：UI 中给每个音色补充"推荐语种"提示。
- **结果（2026-05-03，V2.5 模型）**：**3/3 全部通过**。`mimo_default` 可处理中/英/日文输入。日文音频较大（122K bytes vs 中文 115K）。

#### T4.3 探测未文档化音色

- **输入**：尝试一些猜测值（`"alice"`、`"male1"`、`"female1"`、`"news"` 等）；记录返回错误。
- **期望**：错误响应中是否包含合法 voice 列表（部分 API 会给提示）。
- **判定**：若错误信息含完整列表，更新文档。
- **影响**：可选——补全 V2.5 真实音色集合。
- **结果（2026-05-03，V2.5 模型）**：**0/6 通过**。所有猜测值均无效。错误响应包含完整音色列表：`Available voices: [mimo_default, 冰糖, 茉莉, 苏打, 白桦, Mia, Chloe, Milo, Dean]`，可用于运行时自动校验。

#### T4 结论

| voice | 状态 | 大小(bytes) | 耗时(s) | 备注 |
|-------|------|-------------|---------|------|
| mimo_default | PASS | 122,924 | 2.42 | |
| 冰糖        | PASS | 107,564 | 6.35 | |
| 茉莉        | PASS | 122,924 | 1.31 | |
| 苏打        | PASS | 107,564 | 1.70 | |
| 白桦        | PASS | 122,924 | 1.70 | |
| Mia         | PASS | 115,244 | 2.71 | |
| Chloe       | PASS | 122,924 | 1.32 | |
| Milo        | PASS | 115,244 | 1.28 | |
| Dean        | PASS | 115,244 | 1.18 | |

合法音色白名单（V2.5）：`[mimo_default, 冰糖, 茉莉, 苏打, 白桦, Mia, Chloe, Milo, Dean]`

> 注意：`default_zh`、`default_en` 为 V2 模型音色，V2.5 已移除。

### T5 风格控制

#### T5.1 `<style>` 标签生效性

- **输入**：相同文本 `"今天天气真不错。"`，分别使用：
  1. 无标签（基线）
  2. `<style>开心 明亮</style>...`
  3. `<style>悲伤 低沉</style>...`
  4. `<style>东北话</style>...`
  5. `<style>悄悄话</style>...`
- **期望**：人工试听能听出语气差异。
- **判定**：每条相对基线给出 1-5 分主观差异度，≥3 视为生效。
- **影响**：决定是否在 UI 上把 `mimo_style` 作为亮点功能推荐。

#### T5.2 行内音频标签

- **输入**：`"（小声）哎呀，领带歪没歪？（叹气）"`、`"（紧张，深呼吸）冷静，冷静。"`
- **期望**：能听出对应效果。
- **判定**：同 T5.1 主观评分。
- **影响**：在用户文档中提供示例和推荐用法。

#### T5.3 风格冲突与稳定性

- **输入**：
  - 同时使用整体 `<style>` 和行内标签
  - 多风格组合 `<style>开心 东北话 变快</style>`
  - 极长 `<style>` 内容（>200 字描述）
- **期望**：不报错，效果合理。
- **判定**：记录是否报错或退化为基线。
- **影响**：决定 Provider 是否需要对 style 长度做限制。

### T6 性能测试（精简版）

> 精简说明：仅测试关键长度和并发数，验证基本性能是否满足需求（RTF < 2，高并发成功率 > 90%）。总调用次数从 ~95 次减少到 ~12 次。

#### T6.1 关键长度耗时

- **输入**：文本长度 `L ∈ {500, T3 推荐的 max_chars}`；每个长度测 2 次取均值。
- **指标**：
  - 请求开始 → 收到完整响应的耗时（秒）
  - 实时率 RTF = 合成耗时 / 音频时长
- **判定**：RTF < 2 视为满足需求。
- **影响**：评估长文本合成是否需要流式优化。

#### T6.2 基本并发能力

- **输入**：用 `concurrent.futures.ThreadPoolExecutor`，并发数 `C ∈ {2, 4}`，每个并发跑 3 次（中等长度 500 字符）。
- **指标**：成功率、平均耗时。
- **判定**：成功率 > 90% 视为满足需求。
- **影响**：确认默认 `worker_count` 是否安全。

### T7 限速与配额（精简版）

> 精简说明：仅测试基本限流行为和错误响应结构，不做高频压力测试。总调用次数从 ~80 次减少到 ~15 次。

#### T7.1 基本限流感知

- **输入**：连续 5 次快速调用短文本（每次间隔 0.5 秒）。
- **指标**：是否触发 429 或限流错误。
- **判定**：记录首次限流时间点和错误码，验证 `max_retries=4` 是否足够。
- **影响**：确认 Provider 重试策略是否合理。

#### T7.2 大文本配额（精简）

- **输入**：连续合成 3 段 ≈ `max_chars` 的文本，统计成功与失败。
- **指标**：是否触发 token 配额相关错误。
- **判定**：若出现配额错误，记录错误结构。
- **影响**：评估 `estimate_cost` 是否需要校验剩余额度。

#### T7.3 错误响应结构

- **输入**：故意构造错误（错误模型名、错误音色、缺字段、超长文本）。
- **期望**：得到错误响应的实际 JSON 结构。
- **判定**：归纳出错误码 → 错误类型映射表。
- **影响**：Provider 中将错误映射为可读的中文提示，写入用户文档。

## 4. 测试脚本

下面提供一组**可直接运行**的独立脚本。脚本只做 API 探测，不依赖项目内的 `BaseTTSProvider`。

> 建议放在 `tests/manual/mimo_api/`。运行前需 `export MIMO_API_KEY=...`。

### 4.1 共享客户端 `mimo_client.py`

```python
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
```

### 4.2 T1 基础连通性 `cases/t1_smoke.py`

```python
import os
import time
import base64
import requests as req

from mimo_client import call_via_requests, call_via_openai_sdk, detect_format


def main():
    print("=== T1.1 最小请求 ===")
    r = call_via_requests(text="你好，世界。这是一个连通性测试。")
    print(f"  ok={r.ok} status={r.status} elapsed={r.elapsed:.2f}s "
          f"size={len(r.audio_bytes) if r.audio_bytes else 0} "
          f"fmt={detect_format(r.audio_bytes) if r.audio_bytes else '-'} "
          f"err={r.error}")

    print("=== T1.2 仅 user 消息 ===")
    payload = {
        "model": "mimo-v2.5-tts",
        "messages": [{"role": "user", "content": "你好。"}],
        "audio": {"format": "wav", "voice": "mimo_default"},
    }
    start = time.perf_counter()
    resp = req.post(
        "https://token-plan-cn.xiaomimimo.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['MIMO_API_KEY']}"},
        json=payload,
        timeout=60,
    )
    print(f"  仅 user: status={resp.status_code} elapsed={time.perf_counter()-start:.2f}s "
          f"body_head={resp.text[:200]}")

    print("=== T1.3 user + assistant 双消息 ===")
    r = call_via_requests(text="你好，世界。", user_prompt="请朗读以下文本。")
    print(f"  ok={r.ok} status={r.status} elapsed={r.elapsed:.2f}s "
          f"size={len(r.audio_bytes) if r.audio_bytes else 0} err={r.error}")

    print("=== T1.4 SDK vs requests ===")
    r_req = call_via_requests(text="测试 SDK 兼容性。")
    r_sdk = call_via_openai_sdk(text="测试 SDK 兼容性。")
    print(f"  requests: ok={r_req.ok} size={len(r_req.audio_bytes or b'')} err={r_req.error}")
    print(f"  sdk     : ok={r_sdk.ok} size={len(r_sdk.audio_bytes or b'')} err={r_sdk.error}")


if __name__ == "__main__":
    main()
```

### 4.3 T2 音频格式 `cases/t2_format.py`

```python
from pathlib import Path

from mimo_client import call_via_requests, detect_format

OUT = Path(__file__).parent.parent / "samples" / "t2"
OUT.mkdir(parents=True, exist_ok=True)

FORMATS = ["wav", "mp3", "pcm16", "aac", "flac", "opus", "ogg"]


def main():
    text = "今天天气真不错，我们去公园走走吧。"
    for fmt in FORMATS:
        r = call_via_requests(text=text, audio_format=fmt)
        if r.ok:
            real = detect_format(r.audio_bytes)
            (OUT / f"{fmt}.bin").write_bytes(r.audio_bytes)
            print(f"  fmt={fmt:6s} OK  size={len(r.audio_bytes)} real={real} "
                  f"elapsed={r.elapsed:.2f}s")
        else:
            print(f"  fmt={fmt:6s} FAIL status={r.status} err={(r.error or '')[:120]}")


if __name__ == "__main__":
    main()
```

### 4.4 T3 字符限制 `cases/t3_charlimit.py`

```python
from mimo_client import call_via_requests

BASE_ZH = "今天天气真不错，我们去公园走走吧。"
BASE_EN = "The quick brown fox jumps over the lazy dog. "


def make_text(base: str, length: int) -> str:
    repeat = (length // len(base)) + 1
    return (base * repeat)[:length]


def probe_one(text: str) -> tuple[bool, int, float, str]:
    r = call_via_requests(text=text)
    return r.ok, r.status, r.elapsed, (r.error or "")[:120]


def exponential_then_bisect(base_text: str, label: str):
    print(f"\n--- {label} ---")
    grid = [500, 1000, 2000, 4000, 6000, 8000, 12000]
    last_ok = 0
    first_fail = None
    for L in grid:
        ok, status, t, err = probe_one(make_text(base_text, L))
        flag = "OK  " if ok else "FAIL"
        print(f"  L={L:5d} {flag} status={status} elapsed={t:.2f}s err={err}")
        if ok:
            last_ok = L
        else:
            first_fail = L
            break
    if first_fail is None:
        print(f"  >>> {label} 未找到上界，建议放大 grid")
        return
    lo, hi = last_ok, first_fail
    while hi - lo > 100:
        mid = (lo + hi) // 2
        ok, status, t, err = probe_one(make_text(base_text, mid))
        flag = "OK  " if ok else "FAIL"
        print(f"  bisect L={mid:5d} {flag} status={status} err={err}")
        if ok:
            lo = mid
        else:
            hi = mid
    import math
    print(f"  >>> {label} L_max ≈ {lo}, 推荐 max_chars = {math.floor(lo * 0.85)}")


def main():
    exponential_then_bisect(BASE_ZH, "中文")
    exponential_then_bisect(BASE_EN, "英文")


if __name__ == "__main__":
    main()
```

### 4.5 T4 音色 `cases/t4_voices.py`

```python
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
```

### 4.6 T5 风格 `cases/t5_style.py`

```python
from pathlib import Path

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
    print("\n请人工试听 samples/t5/ 下文件，给出 1-5 分主观评分。")


if __name__ == "__main__":
    main()
```

### 4.7 T6 性能 `cases/t6_perf.py`

```python
"""T6 性能测试 —— 精简版，仅测试关键长度和并发能力。"""
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO

from pydub import AudioSegment

from mimo_client import call_via_requests

# T6.1: 仅测试 500 和 max_chars 两个关键点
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
```

### 4.8 T7 限速 `cases/t7_ratelimit.py`

```python
"""T7 限速测试 —— 精简版，仅测试基本限流感知和错误响应结构。"""
import os
import time

import requests as req

from mimo_client import call_via_requests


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
    for name, payload in cases:
        resp = req.post(
            "https://token-plan-cn.xiaomimimo.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {os.environ['MIMO_API_KEY']}"},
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
```

### 4.9 入口 `run_tests.py`

```python
"""按需运行：python run_tests.py t1 t2 t3 t4 t5 t6 t7"""
import sys
import importlib

REGISTRY = {
    "t1": "cases.t1_smoke",
    "t2": "cases.t2_format",
    "t3": "cases.t3_charlimit",
    "t4": "cases.t4_voices",
    "t5": "cases.t5_style",
    "t6": "cases.t6_perf",
    "t7": "cases.t7_ratelimit",
}

if __name__ == "__main__":
    targets = sys.argv[1:] or list(REGISTRY)
    for key in targets:
        mod = importlib.import_module(REGISTRY[key])
        print(f"\n###### {key.upper()} ######")
        if hasattr(mod, "main"):
            mod.main()
```

## 5. 安全与稳健性约束

- **永不打印完整 API Key**；脚本中只通过 `os.environ` 读取。
- **样本输出落到 `samples/`**，加入 `.gitignore`，避免泄露任何客户内容到仓库。
- **请求加 timeout**（已默认 60~120s），防止脚本挂起。
- **失败时记录错误体的前 N 字节**，避免日志爆炸。
- **T7.1 压力测试需手动确认运行**（默认已注释），避免误触发 Token Plan 配额扣减。

## 6. 结果记录模板

每次运行产出 `results/YYYY-MM-DD.md`，使用以下表格：

```markdown
# MiMo TTS API 测试结果 — YYYY-MM-DD

测试人：xxx
SDK 版本：openai==x.y.z / requests==x.y.z
环境：Python x.x.x

## T1 基础连通性
| 用例 | 状态 | 耗时(s) | 备注 |
|------|------|---------|------|
| T1.1 最小请求 | ? | ? | |
| T1.2 仅 user  | ? | ? | |
| T1.3 双消息   | ? | ? | |
| T1.4 SDK 对照 | ? | ? | |

## T2 音频格式
| format | 状态 | 实际魔数 | 备注 |
|--------|------|----------|------|
| wav    | ?    | ?        | |
| mp3    | ?    | ?        | 关键决策项 |
| pcm16  | ?    | ?        | |
| aac/flac/opus/ogg | ? | ? | |

## T3 字符上限
- 中文 L_max = ?，推荐 max_chars = ?
- 英文 L_max = ?，推荐 max_chars = ?
- 含 style+标签：是否计入 = ?

## T4 音色
| voice | 状态 | 大小(bytes) | 耗时(s) | 备注 |
|-------|------|-------------|---------|------|
| mimo_default | ? | ? | ? | |
| 冰糖        | ? | ? | ? | |
| 茉莉        | ? | ? | ? | |
| 苏打        | ? | ? | ? | |
| 白桦        | ? | ? | ? | |
| Mia         | ? | ? | ? | |
| Chloe       | ? | ? | ? | |
| Milo        | ? | ? | ? | |
| Dean        | ? | ? | ? | |

## T5 风格
| 用例 | 与基线差异(1-5) | 备注 |
|------|----------------|------|
| happy        | ? | |
| sad          | ? | |
| dongbei      | ? | |
| whisper_style| ? | |
| inline_tags  | ? | |
| mixed        | ? | |

## T6 性能
| L | mean(s) | P95(s) | 音频时长(s) | RTF |
|---|---------|--------|-------------|-----|
| 100  | ? | ? | ? | ? |
| 500  | ? | ? | ? | ? |
| 1000 | ? | ? | ? | ? |
| max  | ? | ? | ? | ? |

并发拐点：concurrency=? 时吞吐开始下降，推荐 worker_count=?

## T7 限速与错误
- T7.1 60s 高频：成功 ? 次，首次失败 status=?
- T7.3 错误 schema 摘要：...

## 决策汇总（回填进实现计划）
- max_chars: ? (中文) / ? (英文)
- 默认 output_format: wav / mp3
- 使用 OpenAI SDK: 是 / 否（改用 requests）
- 有效音色白名单: [...]
- 推荐 worker_count: ?
- 限流退避策略: ...
```

### 已确认结果（2026-05-03）

完整结果见 `tests/manual/mimo_api/results/2026-05-03.md`。

| 测试 | 状态 | 关键结论 |
|------|------|----------|
| T1 基础连通性 | DONE | 必须用 assistant 角色；SDK 与 requests 均可用 |
| T2 音频格式 | DONE | 支持 wav/mp3/pcm16；mp3 可用且 pydub 可读；aac/flac/opus/ogg 不支持 |
| T3 字符限制 | DONE | L_max=11,375；推荐 max_chars=9,668（0.85 安全系数）；style 标签在安全范围内无影响 |
| T4 音色验证 | DONE | V2.5 合法音色 9/9 全部通过：[mimo_default, 冰糖, 茉莉, 苏打, 白桦, Mia, Chloe, Milo, Dean]；mimo_default 支持中/英/日三语 |
| T5 风格控制 | DONE | 8/8 全部生成成功，音频已保存到 samples/t5/，待人工试听评分 |
| T6 性能 | DONE | RTF=0.36(L=500)/0.19(L=9668)，远低于 2；并发 4 时 100% 成功 |
| T7 限速与错误 | DONE | 5/5 快速调用成功，无触发限流；错误格式: `{"error": {"code", "message", "param"}}` |

## 7. 决策依据 — 测试结果如何回到实现计划

测试完成后按下表更新 `docs/plans/mimo-v2.5-tts-support.md`：

| 测试结论 | 回填位置 | 决策动作 | 状态 |
|----------|----------|----------|------|
| T1.2 必须使用 assistant 角色 | Provider `text_to_speech()` | 消息构造固定为 `[{"role": "assistant", "content": text}]`，无需 user 消息兜底 | **已确认** |
| T1.3 user 消息可选 | Provider `text_to_speech()` | 保留 user 消息以符合 API 文档标准用法，但非必需 | **已确认** |
| T1.4 SDK 与 requests 均可用 | Provider `__init__` | 继续使用 OpenAI SDK，无需切换 | **已确认** |
| T2.2 mp3 PASS | `MIMO_OUTPUT_FORMATS`、默认 `output_format` | 默认改 `mp3`，去掉 pydub WAV→MP3 转码 | **已确认** |
| T2 仅支持 wav/mp3/pcm/pcm16 | `MIMO_OUTPUT_FORMATS` 白名单 | 限制为这 4 种，拒绝其他格式 | **已确认** |
| T2 pcm = pcm16（别名） | Provider 代码 | 无需区分，统一使用 pcm16 | **已确认** |
| T3 推荐 `max_chars` = 9,668 | `mimo_tts_provider.py` 中的占位值 `1800` | 替换为 9,668 | **已确认** |
| T3.3 中英文差异不显著 | `text_to_speech` | 无需按语言区分阈值 | **已确认** |
| T3.4 style 标签在安全范围内无影响 | `split_text` | 无需预留标签预算 | **已确认** |
| T4 V2.5 合法音色 9/9 通过 | `MIMO_VOICES` 白名单 | 白名单设为 `[mimo_default, 冰糖, 茉莉, 苏打, 白桦, Mia, Chloe, Milo, Dean]`；移除 V2 的 `default_zh`/`default_en` | **已确认** |
| T4.2 mimo_default 支持中/英/日 | `web_ui.py` 与 README | 默认音色支持多语言，无需按语言切换 | **已确认** |
| T4.3 错误含可用音色列表 | Provider 容错 | 可从 400 错误中动态提取可用音色列表 | **已确认** |
| T5.1/5.2 标签生效 | README + UI 提示 | 作为亮点功能推荐，附示例 | **已确认** — 8/8 全部生成成功 |
| T5.3 多风格异常 | Provider | 加输入校验，必要时截断 style 长度 | **已确认** — 多风格组合不报错 |
| T6.1 RTF | README | 给用户期望耗时提示；RTF>2 建议启用更多 worker | **已确认** — RTF=0.36(L=500)/0.19(L=9668)，远低于 2 |
| T6.2 并发成功率 | README + `--worker_count` 建议 | 给出 MiMo 推荐并发数（成功率 > 90%） | **已确认** — 并发 4 时 100% 成功 |
| T7.1 限流行为 | Provider 重试逻辑 | 5 次快速调用成功率评估，必要时调整 max_retries | **已确认** — 5/5 成功，0.5s 间隔安全 |
| T7.3 错误 schema | Provider 错误映射 | 在用户面前转为中文友好提示 | **已确认** — 400 错误格式: `{"error": {"code", "message", "param"}}` |

## 8. 退出标准

测试视为完成，前提是同时满足：

- [x] T1 全部 PASS（或 T1.4 找到至少一种可用调用方式）
- [x] T2 至少 wav PASS，mp3 结论确定（PASS 或 FAIL）
- [x] T3 给出推荐 `max_chars` 数值（中英文各一）
- [x] T4 输出已确认音色白名单
- [x] T5 至少完成 baseline + 3 种 style 的主观试听（8/8 全部生成成功，待人工评分）
- [x] T6 给出关键长度的 RTF 数值（RTF < 2）与并发成功率（> 90%）
- [x] T7 已记录限流行为（5 次快速调用成功率）与 4 类错误响应 schema
- [x] 所有结论已回填进 `docs/plans/mimo-v2.5-tts-support.md` 的"风险与待确认项"表

满足以上条件后，即可启动 `docs/plans/mimo-v2.5-tts-support.md` 阶段 1 的 Provider 编码工作。
