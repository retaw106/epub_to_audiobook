"""章节选择辅助工具函数。"""

import re
from typing import List, Optional


def parse_chapter_input(text: str) -> List[int]:
    """
    解析用户输入的章节字符串，支持单个数字、逗号分隔列表、
    短横线范围及混合形式。
    例如：'1,3,5' -> [1,3,5]；'1-5,8,10-12' -> [1,2,3,4,5,8,10,11,12]
    抛出 ValueError（含友好提示）当格式非法或出现非正整数时。
    """
    text = text.strip()
    if not text:
        raise ValueError("章节输入不能为空。")

    result: List[int] = []
    # 按逗号分割
    parts = [p.strip() for p in text.split(",")]
    for part in parts:
        if not part:
            continue
        # 检查是否为范围（如 1-5）
        range_match = re.match(r"^(\d+)\s*-\s*(\d+)$", part)
        if range_match:
            start = int(range_match.group(1))
            end = int(range_match.group(2))
            if start < 1:
                raise ValueError(f"章节编号必须为正整数，得到：{start}")
            if end < start:
                raise ValueError(f"范围结束值 {end} 小于起始值 {start}")
            result.extend(range(start, end + 1))
        elif re.match(r"^\d+$", part):
            num = int(part)
            if num < 1:
                raise ValueError(f"章节编号必须为正整数，得到：{num}")
            result.append(num)
        elif re.match(r"^-\d+$", part):
            raise ValueError(f"章节编号必须为正整数，得到：{part}")
        else:
            raise ValueError(
                f"无效的章节格式：'{part}'。支持格式：数字、逗号分隔列表（如 1,3,5）、"
                "范围（如 1-5）或混合（如 1-3,5,7-9）"
            )

    # 去重并保序
    seen: set = set()
    unique_result: List[int] = []
    for x in result:
        if x not in seen:
            seen.add(x)
            unique_result.append(x)
    return unique_result


def validate_chapter_input(text: str, total_chapters: int) -> Optional[str]:
    """
    验证章节输入字符串，返回 None 表示合法，
    返回字符串表示错误消息（供 UI 展示）。
    total_chapters=0 时跳过范围校验（EPUB 尚未加载）。
    """
    text = text.strip()
    if not text:
        return "章节输入不能为空。"
    try:
        indices = parse_chapter_input(text)
    except ValueError as e:
        return str(e)
    if total_chapters > 0:
        out_of_range = [i for i in indices if i > total_chapters]
        if out_of_range:
            return f"章节编号 {out_of_range} 超出范围（共 {total_chapters} 章）。"
    return None


def get_epub_chapter_count(epub_path: str) -> int:
    """
    快速获取 EPUB 的章节数（过滤空章节后的实际数量），
    用于动态更新 UI 滑块上限。
    """
    from audiobook_generator.config.general_config import GeneralConfig
    from audiobook_generator.book_parsers.base_book_parser import get_book_parser

    try:
        config = GeneralConfig(None)
        config.input_file = epub_path
        config.title_mode = "auto"
        config.newline_mode = "double"
        config.remove_endnotes = False
        config.remove_reference_numbers = False
        config.search_and_replace_file = None

        book_parser = get_book_parser(config)
        chapters = book_parser.get_chapters("\n")
        # Filter out empty chapters (same logic as AudiobookGenerator.run)
        chapters = [(t, txt) for t, txt in chapters if txt.strip()]
        return len(chapters)
    except Exception:
        return 0
