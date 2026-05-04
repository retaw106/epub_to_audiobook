# 小米 MiMo TTS 语音合成调研报告

> 调研时间：2026-05-03
> 信息来源：官方文档、社区集成项目、第三方 API 文档

## 1. MiMo-V2.5-TTS 模型系列概述

MiMo-V2.5-TTS 是小米推出的语音合成模型系列，构建于 Audio Tokenizer 和多码本联合语音-文本建模架构之上，基于超过 1 亿小时语音数据预训练，并通过多维度强化学习进行优化。

### 1.1 三个模型

| 模型 | 说明 | 适用场景 |
|------|------|----------|
| **MiMo-V2.5-TTS** | 标准 TTS，内置精选高质量音色库，支持风格指令跟随 | 有声书、播报、语音助手 |
| **MiMo-V2.5-TTS-VoiceDesign** | 通过自然语言描述创建全新音色，无需参考音频 | 游戏 NPC、动画角色、品牌 IP |
| **MiMo-V2.5-TTS-VoiceClone** | 从少量音频样本忠实复刻目标音色，保留音色身份 | 播客、配音演员、品牌代言人 |

### 1.2 核心能力

- **自然语言风格指令**：用纯文本描述想要的声音效果（如"温柔讲述风"、"愤怒但保持冷静"），无需预定义标签
- **音频标签控制**：在文本中嵌入细粒度控制标签（如 `[crying]`、`[pause]`、`[whisper]`）
- **丰富文本理解**：全大写自动加重音、字符重复映射为节奏和情感强度、标点影响语调
- **自动风格推断**：模型可根据文本内容自动推断合适的说话风格
- **唱歌能力**：同一模型同时支持说话和唱歌，是目前唯一原生支持两者的商用 TTS API

### 1.3 技术架构特点

- Audio multi-layer codebook 架构，高保真离散 token 空间
- 多维度强化学习优化
- 支持情绪过渡、中途语气转变等高级表达

## 2. API 接口规范

### 2.1 端点与认证

| 项目 | 值 |
|------|-----|
| **Base URL** | `https://token-plan-cn.xiaomimimo.com/v1` |
| **端点** | `POST /v1/chat/completions` |
| **认证方式 1** | `Authorization: Bearer <MIMO_API_KEY>` |
| **认证方式 2** | `api-key: <MIMO_API_KEY>` |
| **Content-Type** | `application/json` |

### 2.2 请求格式

**与标准 OpenAI TTS 的关键差异：MiMo 不使用 `/v1/audio/speech` 端点，而是复用 Chat Completions 格式。** 待合成文本必须放在 `assistant` 角色消息中。

```json
{
  "model": "mimo-v2.5-tts",
  "messages": [
    {"role": "user", "content": "（可选，影响语气风格）"},
    {"role": "assistant", "content": "<style>温柔讲述风</style>今天天气真不错，我们去公园走走吧。"}
  ],
  "audio": {
    "format": "wav",
    "voice": "mimo_default"
  }
}
```

**关键字段说明：**

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model` | string | 是 | 固定 `"mimo-v2.5-tts"` |
| `messages` | array | 是 | 待合成文本**必须放在 `assistant` 消息中** |
| `messages[].role` | string | 是 | `user`（可选）或 `assistant`（必填） |
| `messages[].content` | string | 是 | 待合成文本，可包含风格标签和音频标签 |
| `audio.format` | string | 是 | 非流式用 `"wav"`，流式用 `"pcm16"` |
| `audio.voice` | string | 是 | 预置音色名称 |

### 2.3 响应格式

响应遵循 Chat Completions 结构，音频数据在 `choices[0].message.audio.data` 中以 Base64 编码返回：

```json
{
  "choices": [{
    "message": {
      "audio": {
        "data": "<Base64 编码的 WAV 音频>"
      }
    }
  }]
}
```

### 2.4 流式与非流式

| 模式 | `audio.format` | 说明 |
|------|----------------|------|
| 非流式 | `"wav"` | 返回完整 WAV 文件 |
| 流式 | `"pcm16"` | 返回 PCM16 数据，需拼接 |

> 注意：MiMo TTS 的流式调用与 OpenAI 不同，使用 `stream: true` 参数而非 Server-Sent Events。

## 3. 预置音色

### 3.1 V2 音色（mimo-v2-tts 模型）

| 音色名称 | voice 参数 | 说明 |
|---------|-----------|------|
| MiMo-默认 | `mimo_default` | 默认音色 |
| MiMo-中文女声 | `default_zh` | 中文女声 |
| MiMo-英文女声 | `default_en` | 英文女声 |

### 3.2 V2.5 音色（mimo-v2.5-tts 模型，已通过 API 验证）

| 音色名称 | voice 参数 | 说明 |
|---------|-----------|------|
| MiMo-默认 | `mimo_default` | 默认音色（通用） |
| 冰糖 | `冰糖` | 中文音色 |
| 茉莉 | `茉莉` | 中文音色 |
| 苏打 | `苏打` | 中文音色 |
| 白桦 | `白桦` | 中文音色 |
| Mia | `Mia` | 英文音色（注意大小写） |
| Chloe | `Chloe` | 英文音色（注意大小写） |
| Milo | `Milo` | 英文音色（注意大小写） |
| Dean | `Dean` | 英文音色（注意大小写） |

> **重要**：V2 与 V2.5 的音色列表完全不同。V2 的 `default_zh`/`default_en` 在 V2.5 中已移除。V2.5 中文音色使用中文名（非拼音），英文音色区分大小写。合法列表由 API 错误响应确认：`Available voices: [mimo_default, 冰糖, 茉莉, 苏打, 白桦, Mia, Chloe, Milo, Dean]`。

### 3.3 多语言支持（T4.2 验证）

`mimo_default` 音色已验证支持以下语言：

| 语言 | 状态 | 说明 |
|------|------|------|
| 中文 (zh) | ✅ 通过 | 原生支持 |
| 英文 (en) | ✅ 通过 | 原生支持 |
| 日文 (ja) | ✅ 通过 | 原生支持 |

> 其他音色的多语言能力待验证。英文音色（Mia/Chloe/Milo/Dean）主要用于英文场景，中文音色（冰糖/茉莉/苏打/白桦）主要用于中文场景。

## 4. 风格控制

### 4.1 整体风格标签

使用 `<style>...</style>` 标签包裹风格描述，放在文本开头：

```text
<style>温柔讲述风</style>第一章：在很久很久以前……

<style>开心 明亮</style>今天天气真不错！

<style>东北话</style>哎呀妈呀，这天儿也忒冷了吧！
```

**支持的风格类型：**

| 类型 | 示例 |
|------|------|
| 情绪 | 开心、悲伤、生气、温柔、紧张 |
| 语速 | 变快、变慢 |
| 方言 | 东北话、粤语、四川话、河南话 |
| 风格 | 悄悄话、夹子音、台湾腔、温柔讲述风 |
| 角色 | 孙悟空、林黛玉 |
| 特殊 | 唱歌（不可与其他风格混用） |

多风格写法：将多个风格写在同一标签内，分隔符不限。

### 4.2 音频标签（细粒度控制）

在文本中直接嵌入自然语言音频标签：

```text
（紧张，深呼吸）呼……冷静，冷静。不就是一个面试吗……
（语速加快）自我介绍已经背了五十遍了，应该没问题的。
（小声）哎呀，领带歪没歪？
```

支持的事件类型：
- 咳嗽 — 自然的清嗓子和咳嗽声
- 停顿 — 有意义的沉默
- 犹豫填充词 — "嗯……"、"呃……"
- 叹气 — 呼气和深呼吸
- 笑声 — 从轻笑到突然大笑

### 4.3 自动风格推断

无需显式风格标签，模型可根据文本内容自动调整：
- 疑问句自动升调
- 愤怒爆发自动切换为尖锐急促的语调
- 温柔告白自动放慢语速、降低音量

## 5. 与现有项目的集成分析

### 5.1 与 OpenAI TTS Provider 的差异

| 维度 | OpenAI TTS | MiMo TTS |
|------|-----------|----------|
| 端点 | `/v1/audio/speech` | `/v1/chat/completions` |
| SDK | `client.audio.speech.create()` | `client.chat.completions.create()` |
| 文本位置 | `input` 参数 | `messages[assistant].content` |
| 风格控制 | `instructions` 参数（仅 gpt-4o-mini-tts） | `<style>` 标签 + 音频标签 |
| 输出格式 | mp3/aac/flac/opus/wav | wav/mp3/pcm/pcm16 |
| 音色 | alloy/ash/ballad 等 11 个 | mimo_default + 8 个 V2.5 音色（冰糖/茉莉/苏打/白桦/Mia/Chloe/Milo/Dean） |
| 成本模型 | 按 token 计费 | Token Plan 订阅制 |

**关键：不能直接复用 OpenAI TTS Provider，需要新建 MiMo TTS Provider。** MiMo 的 API 格式是 Chat Completions 而非 audio.speech，请求结构完全不同。

### 5.2 与项目 BaseTTSProvider 的适配

需要实现的接口方法：

```python
class MiMoTTSProvider(BaseTTSProvider):
    def text_to_speech(self, text: str, output_file: str, audio_tags: AudioTags):
        # 1. 文本分块（使用现有 split_text）
        # 2. 构造 Chat Completions 请求
        # 3. 解析 Base64 音频响应
        # 4. 合并音频片段

    def estimate_cost(self, total_chars) -> float:
        # Token Plan 订阅制，需要确认计费方式

    def get_break_string(self) -> str:
        return "   "

    def get_output_file_extension(self) -> str:
        return "wav"  # 或 mp3（需确认）
```

### 5.3 音频格式处理

MiMo API 默认返回 WAV 格式。项目现有流程使用 MP3，有两种方案：

1. **请求 mp3 格式**：确认 MiMo 是否支持 `audio.format: "mp3"`（部分第三方实现表明支持）
2. **本地转换**：使用 pydub 将 WAV 转换为 MP3（已有依赖）

### 5.4 文本分块策略

MiMo API 未明确公布单次请求字符数限制。建议：

1. 初始值参考 OpenAI TTS 的 1800 字符限制
2. 实际测试确定安全值
3. 使用现有的 `split_text()` 函数进行多语言分块

## 6. 集成实现要点

### 6.1 新增文件

| 文件 | 说明 |
|------|------|
| `audiobook_generator/tts_providers/mimo_tts_provider.py` | MiMo TTS Provider 实现 |

### 6.2 需修改的文件

| 文件 | 变更 |
|------|------|
| `audiobook_generator/tts_providers/base_tts_provider.py` | 添加 `TTS_MIMO = "mimo"` 常量，更新 `get_supported_tts_providers()` 和 `get_tts_provider()` |
| `audiobook_generator/config/general_config.py` | 添加 MiMo 特定配置字段（style、voice） |
| `main.py` | 添加 `--mimo_style`、`--mimo_voice` 参数 |
| `audiobook_generator/ui/web_ui.py` | 添加 MiMo TTS UI 选项 |

### 6.3 环境变量

| 变量 | 说明 | 必填 |
|------|------|------|
| `MIMO_API_KEY` | MiMo API 密钥 | 是 |
| `MIMO_BASE_URL` | 自定义 API 端点 | 否（默认 `https://token-plan-cn.xiaomimimo.com/v1`） |

### 6.4 请求构造示例

```python
import requests
import base64
from openai import OpenAI

# 使用 OpenAI SDK（兼容接口）
client = OpenAI(
    api_key=os.environ["MIMO_API_KEY"],
    base_url="https://token-plan-cn.xiaomimimo.com/v1"
)

style_prefix = f"<style>{style}</style>" if style else ""
content = style_prefix + text

response = client.chat.completions.create(
    model="mimo-v2.5-tts",
    messages=[
        {"role": "user", "content": "请朗读以下文本。"},
        {"role": "assistant", "content": content}
    ],
    audio={"format": "wav", "voice": voice_name}
)

audio_b64 = response.choices[0].message.audio.data
audio_bytes = base64.b64decode(audio_b64)
```

### 6.5 不使用 OpenAI SDK 的替代方案

由于 MiMo TTS 的请求格式与标准 OpenAI audio.speech 不同，也可以使用 `requests` 库直接调用：

```python
response = requests.post(
    "https://token-plan-cn.xiaomimimo.com/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    },
    json={
        "model": "mimo-v2.5-tts",
        "messages": [
            {"role": "assistant", "content": content}
        ],
        "audio": {"format": "wav", "voice": voice_name}
    }
)
```

## 7. Token Plan 订阅

用户已订阅小米 MiMo Token Plan。官方订阅页面为 `https://platform.xiaomimimo.com/docs/zh-CN/tokenplan/subscription`。

> 注意：Token Plan 的具体价格和额度信息因页面为 JS 渲染未能完整获取。建议用户登录平台查看当前订阅详情。MiMo-V2.5-TTS 系列目前限时免费。

## 8. 与现有实现计划的对比

项目已有实现计划 `docs/plans/mimo-v2.5-tts-support.md`，本调研报告与其主要差异和补充：

1. **API 格式确认**：MiMo TTS 使用 Chat Completions 端点，不是 audio.speech 端点，与现有计划一致
2. **音色列表补充**：V2.5 共 9 个音色（mimo_default + 冰糖/茉莉/苏打/白桦 + Mia/Chloe/Milo/Dean），已通过 API 验证全部有效
3. **OpenAI SDK 兼容性**：可以使用 OpenAI SDK 调用，但需指定 `base_url`，请求格式不同
4. **音频格式**：支持 wav 和 mp3，mp3 格式可能需要确认
5. **流式支持**：非流式用 wav，流式用 pcm16
6. **风格控制**：自然语言风格指令是核心差异化能力，对有声书场景特别有价值

## 9. 下一步行动建议

1. **API 测试**：使用 MiMo API Key 实际调用 API，确认：
   - 单次请求字符数限制
   - 实际支持的音频格式（wav/mp3）
   - V2.5 完整音色列表
   - 响应时间（对长文本分块的影响）

2. **成本评估**：确认 Token Plan 下 TTS 的计费方式和配额

3. **实现 Provider**：按照 `docs/plans/mimo-v2.5-tts-support.md` 的计划实施，重点注意：
   - 使用 Chat Completions 格式而非 audio.speech
   - 实现 `<style>` 标签支持
   - 处理 WAV 到 MP3 的格式转换

4. **测试验证**：对中英文有声书内容进行实际测试，评估合成质量
