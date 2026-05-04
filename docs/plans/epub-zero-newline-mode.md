# 实施计划：EPUB 解析器 "zero" 换行模式

> 配套文档：
> - EPUB 解析器：`audiobook_generator/book_parsers/epub_book_parser.py`
> - CLI 入口：`main.py`
> - WebUI：`audiobook_generator/ui/web_ui.py`
> - 现有解析器测试：`tests/audiobook_generator/book_parsers/epub_book_parser_test.py`

## 概述

为 EPUB 书籍解析器添加 `zero` 换行模式，解决部分 EPUB 文件以 `</p><p>` 形式（标签间无换行符）分隔段落时，`get_text()` 提取文本后段落边界全部丢失的问题。`zero` 模式在调用 `get_text()` 之前，先对 HTML DOM 中每个 `<p>` 标签末尾插入 `break_string` 标记，从而在提取文本时保留段落停顿信息。

## 需求

- 新增 `newline_mode` 枚举值 `"zero"`，作为现有 `single`/`double`/`none` 的补充
- `zero` 模式必须在 `BeautifulSoup.get_text()` 调用之前处理 DOM，而非在纯文本上做正则替换
- 所有带属性的 `<p>` 标签（如 `<p class="indent">`）必须被正确识别
- 自闭合 `<p/>` 标签（空段落）不应产生连续 `break_string`
- 嵌套在 `<div>`、`<blockquote>`、`<section>` 等容器内的 `<p>` 标签必须被正确处理
- `break_string` 由 TTS provider 决定（Azure/Edge 使用 `" @BRK#"`，OpenAI/MiMo 使用 `"   "`，Piper 使用 `"."`），`zero` 模式复用同一 `break_string` 参数，不引入新参数
- CLI（`main.py`）和 WebUI（`audiobook_generator/ui/web_ui.py`）必须同步暴露 `zero` 选项
- 新功能单元测试覆盖率不低于 80%

## 受影响文件

| 文件 | 变更类型 | 描述 |
|------|---------|------|
| `audiobook_generator/book_parsers/epub_book_parser.py` | 修改 | 在 `get_chapters()` 中添加 `zero` 模式分支 |
| `main.py` | 修改 | 将 `"zero"` 加入 `--newline_mode` 的 `choices` 列表，更新帮助文本 |
| `audiobook_generator/ui/web_ui.py` | 修改 | 将 `"zero"` 加入 `new_line_mode` 下拉框选项，更新 info 文本 |
| `tests/audiobook_generator/book_parsers/epub_book_parser_test.py` | 修改 | 添加 `zero` 模式专项测试用例 |

## 架构分析

### 现有换行模式处理流程

```
item.get_content()          → 原始 HTML bytes
BeautifulSoup(content)      → DOM 树
soup.get_text(strip=False)  → raw 纯文本（此时 </p><p> 间的边界已丢失）
re.sub(pattern, break_string, raw)  → 按换行符模式替换
re.sub(r"\s+", " ", cleaned_text)  → 收缩多余空白
```

`zero` 模式的核心差异：在 `soup.get_text()` 之前操作 DOM，向每个 `<p>` 标签的末尾插入标记文本，使边界在 `get_text()` 提取时自然保留。

### `zero` 模式处理流程

```
item.get_content()          → 原始 HTML bytes
BeautifulSoup(content)      → DOM 树
↓ [新增] 遍历所有 <p> 标签，在每个标签末尾追加 break_string NavigableString
soup.get_text(strip=False)  → raw 纯文本（包含 break_string 标记）
re.sub(r"\s+", " ", raw.strip())  → 收缩多余空白（break_string 中的空格已合并，需特别处理）
```

### 关键技术决策

**为什么在 DOM 层操作而不是在 get_text() 之后用正则？**

`get_text()` 调用完成后，`</p><p>` 段落边界已不可见；在纯文本层面无法区分"原文中就没有空格"和"两个段落之间的边界"。DOM 层操作是唯一可靠的方案。

**为什么使用 `NavigableString` 追加而不是修改 `soup.get_text(separator=...)`？**

`separator` 参数对所有标签边界生效（包括 `<span>`、`<em>`、`<a>` 等内联标签），会在不应有停顿的地方插入 `break_string`。仅针对 `<p>` 标签追加 `NavigableString` 精度更高。

**step 2 的 `re.sub(r"\s+", " ", cleaned_text)` 对 `break_string` 的影响**

- Azure/Edge 的 `break_string` 为 `" @BRK#"`，其中含空格前缀，step 2 中多个连续空格会被合并为单个空格，不影响标记本身（`@BRK#` 部分无空格）。
- MiMo/OpenAI 的 `break_string` 为 `"   "`（三个空格），step 2 会将其压缩为单个空格，使 `break_string` 失效。

  但实际上对于这类提供商，`zero` 模式插入的三个空格也会与周围文字的空格合并——这与 `single`/`double` 模式对这类提供商的行为一致（它们在 step 2 后同样只剩单个空格分隔）。

  **结论**：`zero` 模式的 step 1 将 `break_string` 插入 DOM 后，step 2 的行为与现有模式一致，无需特殊处理。整体行为对用户透明。

## 实施步骤

### 阶段 1：核心解析逻辑（epub_book_parser.py）

**在 `get_chapters()` 中添加 `zero` 模式分支**

在现有 `if/elif` 链的最后一个 `elif self.config.newline_mode == "none"` 之后、`else: raise ValueError` 之前，插入新的 `elif self.config.newline_mode == "zero"` 分支。

分支逻辑：
1. 遍历 `soup.find_all("p")`，对每个 `<p>` 标签，使用 `tag.append(NavigableString(break_string))` 在其内部末尾追加 `break_string` 字符串。
2. 调用 `raw = soup.get_text(strip=False)` 提取包含 `break_string` 标记的纯文本。
3. 对 `raw` 执行 `raw.strip()` 后，不做换行符替换，直接赋值为 `cleaned_text`。
4. 后续流程（step 2 的 `\s+` 压缩、endnotes 移除、search_and_replace 等）与现有模式完全相同，无需更改。

提取私有静态方法 `_inject_break_string_into_paragraphs(soup, break_string)` 以方便单元测试。

### 阶段 2：CLI 更新（main.py）✅

将 `"zero"` 加入 `--newline_mode` 的 `choices=["single", "double", "none"]` 列表，更新帮助文本说明 `zero` 模式的用途。

### 阶段 3：WebUI 更新（web_ui.py）✅

将 `"zero"` 加入 `new_line_mode` 下拉框选项，更新 info 文本。

### 阶段 4：测试 ✅

添加 `zero` 模式专项测试用例（详见下方测试策略）。

## 测试策略

### 测试用例

| 编号 | 用例 | 输入 | 断言 |
|------|------|------|------|
| TC-01 | 标准相邻段落无换行符 | `<p>First</p><p>Second</p>` | 每段后有 `break_string` |
| TC-02 | 段落间有换行符（兼容传统） | `<p>A</p>\n<p>B</p>` | 仍正确插入，无重复标记 |
| TC-03 | 自闭合空段落 `<p/>` | `<p>Content</p><p/><p>More</p>` | 3 个 break_string，无叠加 |
| TC-04 | 带属性的 `<p>` 标签 | `<p class="indent">First</p><p id="p2">Second</p>` | 均被正确处理 |
| TC-05 | 嵌套在容器内的 `<p>` | `<div><p>Inside</p></div>` | 嵌套 `<p>` 被找到 |
| TC-06 | `<p>` 内含内联标签 | `<p>Hello <em>world</em> end</p>` | break_string 在末尾 |
| TC-07 | 无 `<p>` 标签的文档 | `<h1>Title</h1>` | 不崩溃，无 break_string |
| TC-08 | 空文档 | `<body></body>` | 返回空，不异常 |
| TC-09 | Piper 风格 break_string `"."` | 标准段落 | 正确插入句号 |
| TC-10 | 集成测试（Robinson Crusoe EPUB） | 使用现有示例 EPUB | 章节数与 double 模式一致 |
| TC-11 | 无效 newline_mode 仍抛出 ValueError | `newline_mode="invalid"` | 触发 else 分支 |
| TC-12 | CLI 接受 `--newline_mode zero` | argparse 参数 | config.newline_mode == "zero" |
| TC-13 | `_inject_break_string_into_paragraphs` 返回修改后 soup | 含两个 `<p>` 的 soup | 每段文本末尾为 break_string |
| TC-14 | 不修改原始 soup 现有内容 | 含 `<p>` 的 soup | 原有文本节点不变 |

预计 14 个用例可覆盖新增代码路径的 85%+ 行覆盖率。

## 风险与缓解

| 风险 | 缓解措施 |
|------|---------|
| lxml-xml 对 `<p/>` 自闭合标签处理差异 | TC-03 专项验证，使用与 `get_chapters()` 相同的解析器 |
| MiMo/OpenAI 的纯空格 break_string 被 step 2 合并为单空格 | 这是已有行为，非新引入问题；在帮助文本中说明 |
| 部分 EPUB 用 `<div>` 而非 `<p>` 分段 | `zero` 模式仅针对 `<p>`，其他场景继续用现有模式 |
| `<p>` 数量极多时的性能 | `find_all` + `append` 均为 O(n)，毫秒级 |

## 成功标准

- [x] `newline_mode="zero"` 对 `</p><p>` 无换行符的 HTML 正确插入 `break_string`
- [x] 自闭合 `<p/>`、带属性 `<p>`、嵌套 `<p>` 均被正确处理
- [x] 无 `<p>` 标签的文档不崩溃
- [x] CLI 和 WebUI 均可选择 `zero` 选项
- [x] 现有三种模式的所有已有测试仍然通过（无回归）
- [x] 新增 14 个测试用例全部通过，行覆盖率 >= 80%
