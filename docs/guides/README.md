# 使用指南

本目录包含 EPUB 转有声书工具的详细使用文档。

## 文档列表

### [快速入门](./quickstart.md)
5 分钟快速上手指南，适合首次使用的用户。

### [完整使用指南](./usage_guide.md)
全面的使用文档，包含所有功能和选项的详细说明。

### [TTS 引擎对比](./tts_engines.md)
各 TTS 引擎的详细对比和选择建议。

---

## 按用户类型选择

### 初学者
1. 阅读 [快速入门](./quickstart.md)
2. 使用 Edge TTS（无需 API 密钥）
3. 尝试 Web 界面（最简单）

### 有经验的用户
1. 阅读 [完整使用指南](./usage_guide.md)
2. 根据需求选择 TTS 引擎
3. 探索高级功能

### 开发者
1. 查看 [完整使用指南](./usage_guide.md)
2. 了解各 TTS 引擎的 API 集成
3. 使用 Docker 部署

---

## 按使用场景选择

### 个人使用（免费）
- **推荐**：Edge TTS
- **指南**：[快速入门](./quickstart.md)

### 商业用途
- **推荐**：Azure TTS
- **指南**：[TTS 引擎对比](./tts_engines.md#azure-tts)

### 中文书籍
- **推荐**：Edge TTS + zh-CN 语音
- **指南**：[TTS 引擎对比](./tts_engines.md#中文书籍转换)

### 大批量转换
- **推荐**：Piper TTS（离线）或并行处理
- **指南**：[并行处理](./usage_guide.md#并行处理)

---

## 常见问题

**Q: 我应该选择哪个 TTS 引擎？**
A: 查看 [TTS 引擎对比](./tts_engines.md) 的选择建议部分。

**Q: 如何转换中文书籍？**
A: 查看 [快速入门](./quickstart.md#中文书籍转换) 或 [TTS 引擎对比](./tts_engines.md#中文书籍转换)。

**Q: 生成的文件在哪里？**
A: 在您指定的输出文件夹中，每章一个 MP3 文件。

**Q: 如何在 Audiobookshelf 中使用？**
A: 将输出文件夹导入 Audiobookshelf，它会自动识别章节元数据。

---

## 获取帮助

- 查看 [常见问题](./usage_guide.md#常见问题)
- 访问 [GitHub Issues](https://github.com/p0n1/epub_to_audiobook/issues)
- 加入 [Discord 社区](https://discord.com/invite/pgp2G8zhS7)
