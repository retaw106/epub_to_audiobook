# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

EPUB 有声书转换器 — 将 EPUB 电子书转换为有声书，支持多个 TTS 提供商（Azure、OpenAI、Edge TTS、Piper）。提供 CLI（`main.py`）和 WebUI（`main_ui.py`，基于 Gradio）两种使用方式。

## 环境配置

```bash
uv venv
uv pip install -r requirements.txt
```

所需环境变量取决于 TTS 提供商：
- Azure：`MS_TTS_KEY`、`MS_TTS_REGION`
- OpenAI：`OPENAI_API_KEY`（可选：`OPENAI_BASE_URL`）

## 常用命令

```bash
# 运行 CLI
uv run main.py <input.epub> <output_dir> --tts openai

# 启动 WebUI
uv run main_ui.py --host 0.0.0.0 --port 7860

# 运行全部测试
uv run pytest tests/

# 运行单个测试模块
uv run python -m unittest tests.args_test
```

## 架构

代码库采用分层插件架构：

```
CLI/WebUI 入口
    → GeneralConfig (config/)              # 所有转换参数
    → AudiobookGenerator (core/)           # 主编排引擎
        → BaseBookParser (book_parsers/)   # EPUB 解析
        → BaseTTSProvider (tts_providers/) # TTS 抽象层
        → utils/                           # 文本分割、音频标签、日志
```

### 核心流程

1. `EpubBookParser.get_chapters()` 从 EPUB 提取 `[(title, text), ...]`
2. 文本预处理：换行符规范化、脚注移除、通过 `search_and_replace_file` 执行正则替换
3. 章节标题提取（模式：`auto`、`tag_text`、`first_few`）
4. 成本估算 + 用户确认（`--no_prompt` 可跳过）
5. `multiprocessing.Pool` 并行转换（`--worker_count`）
6. 每章处理：`split_text()` → `tts_provider.text_to_speech()` → `set_audio_tags()`

### 添加新 TTS 提供商

实现 `BaseTTSProvider` 接口：
- `text_to_speech(text, output_file, audio_tags)` — 核心转换
- `estimate_cost(total_chars)` — 成本预估
- `get_break_string()` — SSML 段落分隔符
- `get_output_file_extension()` — 如 `"mp3"`

在 `audiobook_generator/tts_providers/__init__.py` 注册，并在 `config/general_config.py` 和 `ui/web_ui.py` 中添加 CLI/UI 选项。

### 关键模块

| 模块 | 职责 |
|------|------|
| `core/audiobook_generator.py` | 编排、多进程、错误收集 |
| `book_parsers/epub_book_parser.py` | 使用 ebooklib + BeautifulSoup 解析 EPUB |
| `tts_providers/` | 每个提供商一个文件：Azure、OpenAI、Edge、Piper |
| `utils/utils.py` | `split_text()`（多语言、按字符数分块）、`merge_audio_segments()` |
| `utils/log_handler.py` | 多进程安全日志 |
| `config/general_config.py` | 所有配置字段的单一来源 |

### 文本分割

`utils/utils.py` 中的 `split_text()` 处理 TTS API 的字符限制分块，使用 `sentencex` 进行多语言句子边界检测。中文/日文文本需要特殊处理，修改前请先查阅现有逻辑。

## 开发说明

- 项目无 Makefile 和 `pyproject.toml`，使用 `uv pip install -r requirements.txt` 安装依赖。
- 无 lint/格式化配置，推荐使用 `black` 和 `ruff`。
- `--preview` 跳过 TTS 仅输出章节统计，适合在不调用 API 的情况下测试 EPUB 解析。
- WebUI 无认证机制，不可暴露至公网。
- mimo-v2.5-tts 支持的开发计划见 `docs/plans/mimo-v2.5-tts-support.md`。
