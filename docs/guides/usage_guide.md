# EPUB 转有声书工具使用指南

## 目录

- [简介](#简介)
- [系统要求](#系统要求)
- [安装方法](#安装方法)
  - [方法一：源码安装](#方法一源码安装)
  - [方法二：Docker 安装](#方法二docker-安装)
- [环境变量配置](#环境变量配置)
- [使用方法](#使用方法)
  - [命令行界面 (CLI)](#命令行界面-cli)
  - [Web 界面 (WebUI)](#web-界面-webui)
- [TTS 引擎详解](#tts-引擎详解)
  - [Azure TTS](#azure-tts)
  - [OpenAI TTS](#openai-tts)
  - [Edge TTS](#edge-tts)
  - [Piper TTS](#piper-tts)
- [高级功能](#高级功能)
  - [预览模式](#预览模式)
  - [章节范围控制](#章节范围控制)
  - [文本替换](#文本替换)
  - [并行处理](#并行处理)
- [常见问题](#常见问题)
- [示例](#示例)

---

## 简介

EPUB 转有声书工具是一个功能强大的命令行工具，可以将 EPUB 格式的电子书转换为有声书。该工具支持多种 TTS（文本转语音）引擎，生成的音频文件与 [Audiobookshelf](https://github.com/advplyr/audiobookshelf) 完美集成。

**主要特点：**
- 支持多种 TTS 引擎：Azure、OpenAI、Edge TTS、Piper TTS
- 自动生成章节标题元数据
- 支持多种音频输出格式
- 提供命令行和 Web 界面两种使用方式
- 支持并行处理，加速转换
- 输出格式与 Audiobookshelf 兼容

---

## 系统要求

- Python 3.10 或更高版本
- 或 Docker（推荐使用 Docker 以简化安装）
- ffmpeg（如使用某些音频格式转换）

---

## 安装方法

### 方法一：源码安装

#### 步骤 1：克隆仓库

```bash
git clone https://github.com/p0n1/epub_to_audiobook.git
cd epub_to_audiobook
```

#### 步骤 2：创建虚拟环境

```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

#### 步骤 3：安装依赖

```bash
pip install -r requirements.txt
```

**注意：** Python 3.14 用户需要使用本仓库中的更新依赖版本。旧版本可能因 `pydantic-core` 兼容性问题导致安装失败。

### 方法二：Docker 安装

#### 步骤 1：拉取 Docker 镜像

```bash
docker pull ghcr.io/p0n1/epub_to_audiobook:latest
```

#### 步骤 2：运行容器

```bash
docker run -i -t --rm -v ./:/app ghcr.io/p0n1/epub_to_audiobook your_book.epub audiobook_output
```

---

## 环境变量配置

根据您选择的 TTS 引擎，需要设置相应的环境变量：

### Azure TTS

```bash
export MS_TTS_KEY=<your_subscription_key>
export MS_TTS_REGION=<your_region>
```

### OpenAI TTS

```bash
export OPENAI_API_KEY=<your_openai_api_key>
# 可选：自定义端点（如使用兼容服务）
export OPENAI_BASE_URL=<custom_endpoint>
```

### Edge TTS

无需 API 密钥，直接使用即可。

### Piper TTS

无需 API 密钥，但需要本地安装 Piper TTS 可执行文件和模型。

---

## 使用方法

### 命令行界面 (CLI)

#### 基本语法

```bash
python3 main.py <input_file> <output_folder> [options]
```

#### 查看帮助

```bash
python3 main.py -h
```

#### 基本使用示例

```bash
# 使用 Azure TTS 转换
python3 main.py your_book.epub output_folder --tts azure

# 使用 Edge TTS 转换（推荐，无需 API 密钥）
python3 main.py your_book.epub output_folder --tts edge

# 使用 OpenAI TTS 转换
python3 main.py your_book.epub output_folder --tts openai
```

#### 常用选项

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `--tts` | TTS 引擎选择 | azure |
| `--language` | 语言设置 | en-US |
| `--voice_name` | 语音名称 | 引擎默认 |
| `--chapter_start` | 起始章节 | 1 |
| `--chapter_end` | 结束章节 | -1（全部） |
| `--preview` | 预览模式 | 否 |
| `--log` | 日志级别 | INFO |
| `--output_format` | 输出格式 | 引擎默认 |
| `--worker_count` | 并行工作线程数 | 1 |

### Web 界面 (WebUI)

WebUI 提供了一个直观的图形界面，方便用户配置和转换电子书。

#### 启动 WebUI

```bash
python3 main_ui.py
```

默认访问地址：`http://127.0.0.1:7860`

#### 自定义主机和端口

```bash
python3 main_ui.py --host 0.0.0.0 --port 8080
```

#### WebUI 功能

- **文件上传**：拖放 EPUB 文件到浏览器
- **TTS 引擎选择**：在 OpenAI、Azure、Edge、Piper 之间切换
- **语音配置**：选择语言、语音和输出格式
- **高级设置**：所有命令行选项都可通过界面配置
- **实时日志**：在浏览器中查看转换进度
- **预览模式**：测试设置而不生成音频

#### 使用 WebUI 的步骤

1. 上传 EPUB 文件
2. 选择 TTS 引擎标签页
3. 配置引擎特定设置
4. 设置输出目录（可选）
5. 调整高级选项（可选）
6. 点击开始转换
7. 通过日志查看器监控进度

---

## TTS 引擎详解

### Azure TTS

**需要配置：**
- `MS_TTS_KEY`：Azure 订阅密钥
- `MS_TTS_REGION`：Azure 区域

**常用语音：**
- 英文：`en-US-JennyNeural`、`en-US-GuyNeural`
- 中文：`zh-CN-XiaoxiaoNeural`、`zh-CN-YunxiNeural`

**示例命令：**
```bash
python3 main.py book.epub output --tts azure --language zh-CN --voice_name zh-CN-XiaoxiaoNeural
```

### OpenAI TTS

**需要配置：**
- `OPENAI_API_KEY`：OpenAI API 密钥

**支持的模型：**
- `tts-1`：标准模型
- `tts-1-hd`：高清模型
- `gpt-4o-mini-tts`：最新模型（支持 instructions 参数）

**常用语音：**
- alloy、echo、fable、onyx、nova、shimmer

**示例命令：**
```bash
python3 main.py book.epub output --tts openai --model_name tts-1-hd --voice_name fable
```

### Edge TTS

**无需 API 密钥**，基于微软 Edge 浏览器的朗读功能。

**特点：**
- 完全免费
- 语音质量与 Azure TTS 相当
- 支持语速、音量、音调调整

**常用语音：**
- 英文：`en-US-AriaNeural`、`en-US-GuyNeural`
- 中文：`zh-CN-XiaoxiaoNeural`、`zh-CN-YunxiNeural`

**示例命令：**
```bash
python3 main.py book.epub output --tts edge --language zh-CN --voice_name zh-CN-YunxiNeural
```

**语音参数调整：**
```bash
# 调整语速（-50% 到 +100%）
python3 main.py book.epub output --tts edge --voice_rate "+20%"

# 调整音量
python3 main.py book.epub output --tts edge --voice_volume "+10%"

# 调整音调
python3 main.py book.epub output --tts edge --voice_pitch "+5Hz"
```

### Piper TTS

**本地 TTS 引擎**，无需 API 密钥，但需要本地安装。

**安装步骤：**
1. 安装 Piper TTS：参考 [Piper TTS 仓库](https://github.com/rhasspy/piper)
2. 下载语音模型和配置文件
3. 将模型放在 `piper_models/` 目录

**示例命令：**
```bash
# 基本用法
python3 main.py book.epub output --tts piper --model_name piper_models/en_US-libritts_r-medium.onnx

# 自定义路径
python3 main.py book.epub output --tts piper --model_name /path/to/model.onnx --piper_path /path/to/piper

# 多说话人模型
python3 main.py book.epub output --tts piper --model_name model.onnx --piper_speaker 256

# 调整语速和停顿
python3 main.py book.epub output --tts piper --model_name model.onnx --piper_length_scale 1.5 --piper_sentence_silence 0.5
```

---

## 高级功能

### 预览模式

在转换前查看章节信息，不生成音频：

```bash
python3 main.py book.epub output --preview
```

输出示例：
```
Chapter 1: Introduction (1234 chars)
Chapter 2: Getting Started (2345 chars)
...
Total: 50000 chars
```

### 章节范围控制

只转换特定章节：

```bash
# 只转换第 5 到第 10 章
python3 main.py book.epub output --chapter_start 5 --chapter_end 10
```

### 文本替换

创建替换规则文件 `search.conf`：

```text
# 修正缩写
N\.E\.==north east
# 修正发音
Barbadoes==Barbayduss
# 使用正则表达式
Dr\.==Doctor
```

使用替换文件：

```bash
python3 main.py book.epub output --search_and_replace_file search.conf
```

### 并行处理

使用多个工作线程加速转换：

```bash
# 使用 4 个工作线程
python3 main.py book.epub output --worker_count 4
```

**注意：** 章节可能不会按顺序处理，但最终音频文件会正确排列。

---

## 常见问题

### Q: 如何获取 Azure TTS 密钥？

1. 注册 Azure 账户（可免费试用）
2. 在 Azure 门户创建语音资源
3. 获取资源密钥和区域

参考：[Azure TTS 文档](https://learn.microsoft.com/en-us/azure/cognitive-services/speech-service/get-started-text-to-speech)

### Q: 如何获取 OpenAI API 密钥？

1. 访问 [OpenAI 平台](https://platform.openai.com/api-keys)
2. 创建 API 密钥
3. 注意查看 [价格详情](https://openai.com/pricing)

### Q: Edge TTS 有什么限制？

- 无法使用自定义 SSML
- 语音参数有限制
- 需要网络连接

### Q: 转换失败怎么办？

1. 检查 API 密钥是否正确
2. 检查网络连接
3. 查看日志：`--log DEBUG`
4. 尝试预览模式：`--preview`

### Q: 输出格式支持哪些？

- MP3（默认，兼容性最好）
- WAV
- OGG/Opus（文件更小）
- 其他取决于 TTS 引擎

### Q: 如何处理中文书籍？

```bash
python3 main.py book.epub output --tts edge --language zh-CN --voice_name zh-CN-XiaoxiaoNeural
```

---

## 示例

### 示例 1：使用 Edge TTS 转换中文书籍

```bash
python3 main.py 三体.epub 三体有声书 \
  --tts edge \
  --language zh-CN \
  --voice_name zh-CN-YunxiNeural \
  --voice_rate "+10%" \
  --output_format mp3
```

### 示例 2：使用 OpenAI TTS 转换英文书籍

```bash
python3 main.py "The Great Gatsby.epub" "Gatsby Audiobook" \
  --tts openai \
  --model_name tts-1-hd \
  --voice_name fable \
  --speed 0.9
```

### 示例 3：使用 Docker 转换

```bash
docker run -i -t --rm \
  -v ./:/app \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  ghcr.io/p0n1/epub_to_audiobook \
  your_book.epub audiobook_output \
  --tts openai
```

### 示例 4：批量转换（Shell 脚本）

```bash
#!/bin/bash
for epub in *.epub; do
  output="${epub%.epub}_audiobook"
  python3 main.py "$epub" "$output" --tts edge --language en-US
done
```

---

## 相关资源

- [Audiobookshelf](https://github.com/advplyr/audiobookshelf) - 有声书管理平台
- [Edge TTS 语音列表](https://gist.github.com/BettyJJ/17cbaa1de96235a7f5773b8690a20462)
- [Azure TTS 语音列表](https://learn.microsoft.com/en-us/azure/cognitive-services/speech-service/language-support?tabs=tts#text-to-speech)
- [OpenAI TTS 文档](https://platform.openai.com/docs/guides/text-to-speech)
- [Piper TTS](https://github.com/rhasspy/piper)

---

## 许可证

MIT License - 详见 [LICENSE](../../LICENSE) 文件
