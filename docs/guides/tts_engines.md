# TTS 引擎对比指南

本指南帮助您选择最适合的 TTS（文本转语音）引擎。

## 引擎对比

| 特性 | Azure TTS | OpenAI TTS | Edge TTS | Piper TTS |
|------|-----------|------------|----------|-----------|
| **需要 API 密钥** | 是 | 是 | 否 | 否 |
| **免费额度** | 有（免费层） | 无 | 完全免费 | 完全免费 |
| **语音质量** | 优秀 | 优秀 | 优秀 | 良好 |
| **语音选择** | 丰富 | 有限 | 丰富 | 取决于模型 |
| **中文支持** | 优秀 | 优秀 | 优秀 | 取决于模型 |
| **自定义 SSML** | 支持 | 不支持 | 有限 | 不支持 |
| **语速/音调调整** | 支持 | 支持 | 支持 | 支持 |
| **离线使用** | 否 | 否 | 否 | 是 |
| **安装难度** | 中等 | 简单 | 简单 | 复杂 |

---

## 详细对比

### Azure TTS

**优点：**
- 语音质量最高
- 语音选择最丰富
- 支持 SSML 自定义
- 支持多种语言

**缺点：**
- 需要 Azure 账户和 API 密钥
- 超出免费额度后收费
- 配置相对复杂

**适用场景：**
- 商业用途
- 需要最高语音质量
- 需要特定语音或语言

**获取密钥：**
1. 注册 Azure 账户（可免费试用）
2. 创建语音资源
3. 获取密钥和区域

**配置示例：**
```bash
export MS_TTS_KEY=your_key
export MS_TTS_REGION=eastus

python3 main.py book.epub output --tts azure --language zh-CN --voice_name zh-CN-XiaoxiaoNeural
```

---

### OpenAI TTS

**优点：**
- 语音自然度高
- 简单易用
- 支持多种模型
- 支持自定义指令（最新模型）

**缺点：**
- 需要 OpenAI API 密钥
- 按使用量收费
- 语音选择相对有限

**适用场景：**
- 已有 OpenAI API 密钥
- 需要高质量语音
- 想尝试最新 TTS 技术

**支持模型：**
- `tts-1`：标准模型
- `tts-1-hd`：高清模型（质量更高）
- `gpt-4o-mini-tts`：最新模型（支持 instructions）

**配置示例：**
```bash
export OPENAI_API_KEY=your_key

python3 main.py book.epub output --tts openai --model_name tts-1-hd --voice_name fable
```

**使用兼容服务：**
```bash
export OPENAI_BASE_URL=http://localhost:8000/v1
export OPENAI_API_KEY=fake

python3 main.py book.epub output --tts openai --voice_name custom_voice
```

---

### Edge TTS

**优点：**
- 完全免费
- 无需 API 密钥
- 语音质量与 Azure 相当
- 配置简单

**缺点：**
- 需要网络连接
- 自定义 SSML 受限
- 语音参数有限制

**适用场景：**
- 个人使用
- 预算有限
- 快速上手

**推荐语音：**
- 英文：`en-US-AriaNeural`、`en-US-GuyNeural`
- 中文：`zh-CN-XiaoxiaoNeural`、`zh-CN-YunxiNeural`

**配置示例：**
```bash
# 基本用法
python3 main.py book.epub output --tts edge

# 中文语音
python3 main.py book.epub output --tts edge --language zh-CN --voice_name zh-CN-XiaoxiaoNeural

# 调整语速
python3 main.py book.epub output --tts edge --voice_rate "+20%"
```

---

### Piper TTS

**优点：**
- 完全离线使用
- 完全免费
- 无网络依赖
- 可自定义模型

**缺点：**
- 安装配置复杂
- 语音质量取决于模型
- 语音选择有限
- 需要本地计算资源

**适用场景：**
- 无网络环境
- 大批量转换
- 需要离线使用

**安装步骤：**
1. 安装 Piper TTS：参考 [Piper TTS 仓库](https://github.com/rhasspy/piper)
2. 下载语音模型
3. 配置路径

**配置示例：**
```bash
# 基本用法
python3 main.py book.epub output --tts piper --model_name model.onnx

# 指定 Piper 路径
python3 main.py book.epub output --tts piper --model_name model.onnx --piper_path /path/to/piper

# 多说话人模型
python3 main.py book.epub output --tts piper --model_name model.onnx --piper_speaker 256
```

---

## 选择建议

### 首次使用或快速测试

**推荐：Edge TTS**

```bash
python3 main.py your_book.epub output --tts edge
```

理由：
- 无需 API 密钥
- 完全免费
- 配置简单
- 语音质量优秀

### 需要最高质量

**推荐：Azure TTS 或 OpenAI TTS**

```bash
# Azure
python3 main.py book.epub output --tts azure --voice_name en-US-JennyNeural

# OpenAI
python3 main.py book.epub output --tts openai --model_name tts-1-hd
```

### 中文书籍

**推荐：Edge TTS**

```bash
python3 main.py 三体.epub output --tts edge --language zh-CN --voice_name zh-CN-XiaoxiaoNeural
```

### 商业用途

**推荐：Azure TTS**

- 提供商业许可证
- 语音质量最高
- 支持 SSML 定制

### 无网络环境

**推荐：Piper TTS**

```bash
python3 main.py book.epub output --tts piper --model_name local_model.onnx
```

---

## 语音质量对比

1. **Azure TTS** > **OpenAI TTS** > **Edge TTS** > **Piper TTS**
2. Edge TTS 使用与 Azure 相同的神经网络语音引擎，质量非常接近
3. OpenAI TTS 在自然度方面表现优秀
4. Piper TTS 质量取决于所使用的模型

---

## 成本对比

| 引擎 | 免费额度 | 付费价格 |
|------|----------|----------|
| Azure TTS | 50 万字符/月 | $1/百万字符 |
| OpenAI TTS | 无 | $15/百万字符 (tts-1-hd) |
| Edge TTS | 完全免费 | 免费 |
| Piper TTS | 完全免费 | 免费 |

---

## 总结

- **入门推荐**：Edge TTS（免费、简单、质量好）
- **质量优先**：Azure TTS 或 OpenAI TTS
- **离线需求**：Piper TTS
- **中文书籍**：Edge TTS（zh-CN 语音）
