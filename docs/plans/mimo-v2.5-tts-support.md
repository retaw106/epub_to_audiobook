# MiMo-V2.5-TTS 支持实现计划

> 基于 `docs/research/mimo-tts-research.md` 调研结果编写

## 概述

为 epub-to-audiobook 项目添加小米 MiMo-V2.5-TTS 语音合成支持。MiMo TTS 使用 Chat Completions 格式（非标准 audio.speech 端点），需要新建独立的 TTS Provider。

## 前置条件

- 已订阅小米 MiMo Token Plan
- 已获取 `MIMO_API_KEY`（环境变量配置）
- V2.5-TTS 系列当前限时免费

## API 关键要点

> 完整 API 规范见 `docs/research/mimo-tts-research.md` §2

- **端点**: `POST https://token-plan-cn.xiaomimimo.com/v1/chat/completions`（复用 Chat Completions，非 audio.speech）
- **认证**: `Authorization: Bearer <key>` 或 `api-key: <key>`
- **模型名**: `mimo-v2.5-tts`
- **文本位置**: 待合成文本放在 `assistant` 角色消息中（非 `input` 参数）
- **风格控制**: `<style>...</style>` 标签 + 文本内嵌音频标签
- **响应**: `choices[0].message.audio.data` 中 Base64 编码的音频
- **格式**: 非流式用 `wav`，流式用 `pcm16`
- **OpenAI SDK 兼容**: 可通过 `OpenAI(base_url=...)` 调用，但请求构造逻辑不同

### 预置音色（V2.5 已确认）

| voice 参数 | 说明 |
|-----------|------|
| `mimo_default` | 默认音色（通用） |
| `冰糖` | 中文音色 |
| `茉莉` | 中文音色 |
| `苏打` | 中文音色 |
| `白桦` | 中文音色 |
| `Mia` | 英文音色（注意大小写） |
| `Chloe` | 英文音色（注意大小写） |
| `Milo` | 英文音色（注意大小写） |
| `Dean` | 英文音色（注意大小写） |

> 注意：V2 的 `default_zh`、`default_en` 在 V2.5 中已移除。中文音色使用中文名（非拼音），英文音色区分大小写。

## 实现步骤

### 阶段 1：核心 Provider 实现

#### 1.1 新建 MiMo TTS Provider ✅

**新增文件**: `audiobook_generator/tts_providers/mimo_tts_provider.py`

```python
"""MiMo-V2.5-TTS Provider — 使用 Chat Completions 格式调用。"""

import base64
import io
import logging
import math
import os

from audiobook_generator.core.audio_tags import AudioTags
from audiobook_generator.config.general_config import GeneralConfig
from audiobook_generator.tts_providers.base_tts_provider import BaseTTSProvider
from audiobook_generator.utils.utils import split_text, set_audio_tags, merge_audio_segments

logger = logging.getLogger(__name__)

MIMO_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"

MIMO_VOICES = [
    "mimo_default", "冰糖", "茉莉", "苏打", "白桦",
    "Mia", "Chloe", "Milo", "Dean",
]

MIMO_OUTPUT_FORMATS = ["wav", "mp3", "pcm", "pcm16"]  # T2 已确认全部可用；pcm 是 pcm16 的别名


def get_mimo_supported_voices():
    return MIMO_VOICES


def get_mimo_supported_output_formats():
    return MIMO_OUTPUT_FORMATS


class MiMoTTSProvider(BaseTTSProvider):
    def __init__(self, config: GeneralConfig):
        config.model_name = config.model_name or "mimo-v2.5-tts"
        config.voice_name = config.voice_name or "mimo_default"
        config.output_format = config.output_format or "mp3"  # T2 已确认 mp3 可用
        # MiMo 特有：style 指令
        self.style = getattr(config, "mimo_style", None) or None
        super().__init__(config)

        from openai import OpenAI
        self.client = OpenAI(
            api_key=os.environ.get("MIMO_API_KEY"),
            base_url=os.environ.get("MIMO_BASE_URL", MIMO_BASE_URL),
            max_retries=3,  # T7 已确认 0.5s 间隔安全，3 次重试足够
        )

    def text_to_speech(self, text, output_file, audio_tags):
        # T3 已确认：L_max=11375，推荐 max_chars=9668（0.85 安全系数）
        max_chars = 9668

        text_chunks = split_text(text, max_chars, self.config.language)

        audio_segments = []
        chunk_ids = []

        for i, chunk in enumerate(text_chunks, 1):
            chunk_id = f"chapter-{audio_tags.idx}_{audio_tags.title}_chunk_{i}_of_{len(text_chunks)}"
            logger.info(f"Processing {chunk_id}, length={len(chunk)}")
            logger.debug(f"Processing {chunk_id}, length={len(chunk)}, text=[{chunk}]")

            # 构造 assistant 消息内容：可选 style 前缀 + 文本
            content = self._build_content(chunk)

            response = self.client.chat.completions.create(
                model=self.config.model_name,
                messages=[
                    # T1 已确认：只需 assistant 消息，无需 user 消息
                    {"role": "assistant", "content": content},
                ],
                # T1.4 已确认：OpenAI SDK 需通过 extra_body 传递 audio 参数
                extra_body={
                    "audio": {
                        "format": self.config.output_format,
                        "voice": self.config.voice_name,
                    }
                },
            )

            # 解析 Base64 音频
            # T1.4 已确认：SDK 将 audio 字段放在 model_extra 中
            msg = response.choices[0].message
            audio_field = getattr(msg, "audio", None) or (msg.model_extra or {}).get("audio")
            if audio_field is None:
                raise RuntimeError(f"MiMo: 响应中无 audio 字段，chunk={chunk_id}")
            b64 = audio_field["data"] if isinstance(audio_field, dict) else audio_field.data
            audio_bytes = base64.b64decode(b64)

            logger.debug(
                f"Remote server response: size={len(audio_bytes)} bytes"
            )

            audio_segments.append(io.BytesIO(audio_bytes))
            chunk_ids.append(chunk_id)

        merge_audio_segments(
            audio_segments, output_file, self.config.output_format,
            chunk_ids, self.config.use_pydub_merge,
        )
        set_audio_tags(output_file, audio_tags)

    def _build_content(self, text: str) -> str:
        """拼接 style 前缀与待合成文本。"""
        if self.style:
            return f"<style>{self.style}</style>{text}"
        return text

    def get_break_string(self):
        return "   "

    def get_output_file_extension(self):
        return self.config.output_format

    def validate_config(self):
        # T2 已确认：API 支持 wav/mp3/pcm/pcm16，拒绝其他格式
        if self.config.output_format not in MIMO_OUTPUT_FORMATS:
            raise ValueError(
                f"MiMo: 不支持的输出格式 '{self.config.output_format}'。"
                f"支持的格式: {MIMO_OUTPUT_FORMATS}"
            )
        # T4.3 已确认：API 400 错误中包含完整音色列表，与 MIMO_VOICES 一致
        if self.config.voice_name not in MIMO_VOICES:
            raise ValueError(
                f"MiMo: 不支持的音色 '{self.config.voice_name}'。"
                f"可用音色: {MIMO_VOICES}"
            )

    def estimate_cost(self, total_chars):
        # Token Plan 订阅制，暂返回 0；后续根据实际计费补充
        return 0.0
```

**关键设计决策**：

1. **使用 OpenAI SDK**：通过 `OpenAI(base_url=...)` 调用，保持与项目现有依赖一致（OpenAI 包已存在）— T1 已确认
2. **Chat Completions 格式**：请求走 `/chat/completions`，文本放 `assistant` 消息，非标准 audio.speech — T1 已确认
3. **`audio` 通过 `extra_body` 传递**：OpenAI SDK 不原生支持 `audio` 字段，必须用 `extra_body={"audio": {...}}` — T1.4 已确认（直接传 `audio={}` 会被 SDK 忽略）
4. **audio 字段解析走 `model_extra`**：SDK 版本差异导致 `message.audio` 可能为 None，需优先检查 `model_extra` — T1.4 已确认
5. **style 作为配置字段**：通过 `config.mimo_style` 传入，拼接到文本开头 — T5 已确认生效
6. **MP3 默认**：T2 已确认 mp3 可用且 pydub 可读，压缩比 ~6:1，默认 output_format=mp3
7. **max_chars=9668**：T3 已确认 L_max=11375，取 0.85 安全系数
8. **worker_count=4**：T6 已确认并发 4 时 100% 成功

#### 1.2 注册 Provider ✅

**修改文件**: `audiobook_generator/tts_providers/base_tts_provider.py`

```python
# 新增常量
TTS_MIMO = "mimo"

# 更新 get_supported_tts_providers()
def get_supported_tts_providers():
    return [TTS_AZURE, TTS_OPENAI, TTS_EDGE, TTS_PIPER, TTS_MIMO]

# 更新 get_tts_provider() 添加分支
elif config.tts == TTS_MIMO:
    from audiobook_generator.tts_providers.mimo_tts_provider import MiMoTTSProvider
    return MiMoTTSProvider(config)
```

### 阶段 2：配置与 CLI 集成

#### 2.1 更新 GeneralConfig ✅

**修改文件**: `audiobook_generator/config/general_config.py`

新增字段：

```python
mimo_style: str | None = None    # 风格指令，如 "温柔讲述风"、"东北话"
mimo_voice: str | None = None    # 音色，如 "mimo_default"、"冰糖"
```

#### 2.2 更新 CLI 参数 ✅

**修改文件**: `main.py`

```python
mimo_tts_group = parser.add_argument_group(title="mimo specific")
mimo_tts_group.add_argument(
    "--mimo_style",
    default=None,
    help="MiMo TTS 风格指令（如 '温柔讲述风'、'东北话'、'开心'）",
)
mimo_tts_group.add_argument(
    "--mimo_voice",
    default=None,
    choices=get_mimo_supported_voices(),
    help="MiMo TTS 音色选择（默认: mimo_default）",
)
```

同时更新：
- `--tts` 参数的 help 文本，添加 `mimo` 选项说明
- `--worker_count` 的 help 文本，注明 MiMo 推荐值为 4（T6 已确认并发 4 时 100% 成功）

### 阶段 3：Web UI 集成 ✅

**修改文件**: `audiobook_generator/ui/web_ui.py`

在 TTS 提供商选项中添加 `MiMo TTS`，并展示：

- 音色选择下拉框（从 `MIMO_VOICES` 列表）
- 风格指令输入框（自由文本）
- API Key 提示（通过环境变量 `MIMO_API_KEY` 配置）

### 阶段 4：测试 ✅

**新增文件**: `tests/mimo_tts_provider_test.py`

测试用例：

1. **单元测试**：✅ 23 个测试全部通过
   - `_build_content()` 风格标签拼接逻辑
   - `validate_config()` 参数校验（含无效格式、无效音色）
   - `estimate_cost()` 返回值
   - `get_output_file_extension()` 返回值
   - `get_break_string()` 返回值
   - `__init__()` 默认值设置
   - `get_mimo_supported_voices()` / `get_mimo_supported_output_formats()` 辅助函数

2. **集成测试**（需 API Key）：
   - 空 style 调用正常返回音频
   - 带 style 调用正常返回音频
   - 不同音色切换
   - 长文本分块合并

## 文件变更清单

| 文件 | 变更 | 说明 |
|------|------|------|
| `audiobook_generator/tts_providers/mimo_tts_provider.py` | 新增 | Provider 核心实现 |
| `audiobook_generator/tts_providers/base_tts_provider.py` | 修改 | 注册 `TTS_MIMO`，更新工厂函数 |
| `audiobook_generator/config/general_config.py` | 修改 | 添加 `mimo_style`、`mimo_voice` 字段 |
| `main.py` | 修改 | 添加 `--mimo_style`、`--mimo_voice` 参数 |
| `audiobook_generator/ui/web_ui.py` | 修改 | 添加 MiMo TTS UI 选项 |
| `tests/mimo_tts_provider_test.py` | 新增 | 单元测试 |

## 风险与待确认项

| 风险/待确认 | 说明 | 应对 | 状态 |
|-------------|------|------|------|
| ~~消息构造~~ | ~~必须使用 assistant 角色~~ | Provider 固定使用 `{"role": "assistant", "content": text}` | ✅ T1 已确认 |
| ~~SDK 兼容性~~ | ~~OpenAI SDK 能否解析 audio 字段~~ | SDK 与 requests 均可用，继续使用 SDK；`audio` 须经 `extra_body` 传递，响应字段走 `model_extra` | ✅ T1 已确认 |
| ~~字符数限制~~ | ~~MiMo 未明确公布单次请求字符上限~~ | L_max=11375，推荐 max_chars=9668（0.85 安全系数） | ✅ T3 已确认 |
| ~~音频格式~~ | ~~mp3 支持待确认~~ | mp3 可用且 pydub 可读，默认 output_format=mp3 | ✅ T2 已确认 |
| ~~响应时间~~ | ~~长文本分块后多次调用的总耗时~~ | RTF=0.36(L=500)/0.19(L=9668)，远低于 2 | ✅ T6 已确认 |
| ~~订阅配额~~ | ~~Token Plan 下 TTS 的具体配额和限速~~ | 5/5 快速调用成功，0.5s 间隔安全；推荐 worker_count=4 | ✅ T7 已确认 |
| ~~完整音色列表~~ | ~~V2.5 可能有更多音色~~ | 9 个音色全部通过验证 | ✅ T4 已确认 |

## 后续扩展（可选）

1. **VoiceClone 支持**：接入 MiMo-V2.5-TTS-VoiceClone 模型，允许用户提供参考音频克隆音色
2. **VoiceDesign 支持**：接入 MiMo-V2.5-TTS-VoiceDesign 模型，通过文字描述创建音色
3. **流式输出**：使用 `pcm16` 格式实现流式合成，提升长文本响应速度
4. **音频标签增强**：参考 OpenClaw 的 `audioTags` 实现，用 LLM 自动为文本添加音频标签
