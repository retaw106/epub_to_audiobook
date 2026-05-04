# 快速入门指南

本指南将帮助您在 5 分钟内开始使用 EPUB 转有声书工具。

## 最快方式：使用 Edge TTS（无需 API 密钥）

### 第 1 步：克隆并安装

```bash
git clone https://github.com/p0n1/epub_to_audiobook.git
cd epub_to_audiobook
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 第 2 步：转换您的第一本有声书

```bash
python3 main.py your_book.epub output_folder --tts edge
```

就这么简单！您将在 `output_folder` 中找到转换后的 MP3 文件。

---

## 使用 Docker（更简单）

### 第 1 步：拉取镜像

```bash
docker pull ghcr.io/p0n1/epub_to_audiobook:latest
```

### 第 2 步：转换书籍

```bash
docker run -i -t --rm -v ./:/app ghcr.io/p0n1/epub_to_audiobook your_book.epub audiobook_output --tts edge
```

---

## 使用 Web 界面

### 第 1 步：启动 WebUI

```bash
python3 main_ui.py
```

### 第 2 步：打开浏览器

访问 http://127.0.0.1:7860

### 第 3 步：上传并转换

1. 拖放 EPUB 文件到界面
2. 选择 Edge TTS 标签页
3. 选择语音（如 `zh-CN-XiaoxiaoNeural`）
4. 点击"开始"

---

## 中文书籍转换

```bash
python3 main.py 三体.epub 三体有声书 \
  --tts edge \
  --language zh-CN \
  --voice_name zh-CN-XiaoxiaoNeural
```

---

## 下一步

- 查看 [完整使用指南](./usage_guide.md) 了解所有功能
- 了解 [TTS 引擎对比](./usage_guide.md#tts-引擎详解) 选择最适合的引擎
- 探索 [高级功能](./usage_guide.md#高级功能) 如并行处理、文本替换等

---

## 常见问题

**Q: 转换需要多长时间？**
A: 取决于书籍长度和 TTS 引擎。一般 10 万字的书籍使用 Edge TTS 约需 10-20 分钟。

**Q: 生成的文件在哪里？**
A: 在您指定的输出文件夹中，每章一个 MP3 文件。

**Q: 如何在 Audiobookshelf 中使用？**
A: 直接将输出文件夹导入 Audiobookshelf，它会自动识别章节元数据。

---

## 获取帮助

- 查看 [常见问题](./usage_guide.md#常见问题)
- 访问 [GitHub Issues](https://github.com/p0n1/epub_to_audiobook/issues)
- 加入 [Discord 社区](https://discord.com/invite/pgp2G8zhS7)
