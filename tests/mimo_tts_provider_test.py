"""MiMo TTS Provider 单元测试。"""

import unittest
from unittest.mock import patch, MagicMock

from audiobook_generator.tts_providers.mimo_tts_provider import (
    MiMoTTSProvider,
    get_mimo_supported_voices,
    get_mimo_supported_output_formats,
    MIMO_VOICES,
    MIMO_OUTPUT_FORMATS,
)


def make_config(**kwargs):
    """创建一个模拟的 GeneralConfig 对象。"""
    config = MagicMock()
    config.model_name = kwargs.get("model_name", None)
    config.voice_name = kwargs.get("voice_name", None)
    config.output_format = kwargs.get("output_format", None)
    config.mimo_style = kwargs.get("mimo_style", None)
    config.language = kwargs.get("language", "en-US")
    config.use_pydub_merge = kwargs.get("use_pydub_merge", False)
    return config


def make_provider(**kwargs):
    """创建一个已初始化的 MiMoTTSProvider 实例，跳过真实 API 调用。"""
    config = make_config(**kwargs)
    with patch("openai.OpenAI"):
        provider = MiMoTTSProvider(config)
    return provider


class TestMiMoTTSProvider(unittest.TestCase):
    """MiMoTTSProvider 实例方法测试。"""

    # --- _build_content ---

    def test_build_content_without_style(self):
        """无 style 时返回纯文本。"""
        provider = make_provider()
        result = provider._build_content("Hello world")
        self.assertEqual(result, "Hello world")

    def test_build_content_with_style(self):
        """有 style 时文本包裹在 <style> 标签中。"""
        provider = make_provider(mimo_style="温柔讲述风")
        result = provider._build_content("Hello world")
        self.assertEqual(result, "<style>温柔讲述风</style>Hello world")

    def test_build_content_with_none_style(self):
        """mimo_style 为 None 时返回纯文本。"""
        provider = make_provider(mimo_style=None)
        result = provider._build_content("Test")
        self.assertEqual(result, "Test")

    # --- validate_config ---

    def test_validate_config_valid_format(self):
        """有效输出格式 mp3 通过验证。"""
        provider = make_provider(output_format="mp3", voice_name="mimo_default")
        # 不应抛出异常
        provider.validate_config()

    def test_validate_config_valid_wav_format(self):
        """有效输出格式 wav 通过验证。"""
        provider = make_provider(output_format="wav", voice_name="mimo_default")
        provider.validate_config()

    def test_validate_config_valid_pcm_format(self):
        """有效输出格式 pcm 通过验证。"""
        provider = make_provider(output_format="pcm", voice_name="mimo_default")
        provider.validate_config()

    def test_validate_config_valid_pcm16_format(self):
        """有效输出格式 pcm16 通过验证。"""
        provider = make_provider(output_format="pcm16", voice_name="mimo_default")
        provider.validate_config()

    def test_validate_config_invalid_format(self):
        """不支持的输出格式 ogg 应抛出 ValueError。"""
        provider = make_provider(output_format="mp3", voice_name="mimo_default")
        provider.config.output_format = "ogg"
        with self.assertRaises(ValueError) as ctx:
            provider.validate_config()
        self.assertIn("ogg", str(ctx.exception))

    def test_validate_config_valid_voice(self):
        """有效音色 mimo_default 通过验证。"""
        provider = make_provider(output_format="mp3", voice_name="mimo_default")
        provider.validate_config()

    def test_validate_config_valid_chinese_voice(self):
        """有效中文音色冰糖通过验证。"""
        provider = make_provider(output_format="mp3", voice_name="冰糖")
        provider.validate_config()

    def test_validate_config_invalid_voice(self):
        """不支持的音色应抛出 ValueError。"""
        provider = make_provider(output_format="mp3", voice_name="mimo_default")
        provider.config.voice_name = "nonexistent_voice"
        with self.assertRaises(ValueError) as ctx:
            provider.validate_config()
        self.assertIn("nonexistent_voice", str(ctx.exception))

    # --- estimate_cost ---

    def test_estimate_cost(self):
        """estimate_cost 应返回 0.0。"""
        provider = make_provider()
        self.assertEqual(provider.estimate_cost(1000), 0.0)

    def test_estimate_cost_zero_chars(self):
        """estimate_cost 零字符时也返回 0.0。"""
        provider = make_provider()
        self.assertEqual(provider.estimate_cost(0), 0.0)

    # --- get_output_file_extension ---

    def test_get_output_file_extension(self):
        """返回配置的输出格式。"""
        provider = make_provider(output_format="wav")
        self.assertEqual(provider.get_output_file_extension(), "wav")

    def test_get_output_file_extension_mp3(self):
        """返回 mp3 格式。"""
        provider = make_provider(output_format="mp3")
        self.assertEqual(provider.get_output_file_extension(), "mp3")

    # --- get_break_string ---

    def test_get_break_string(self):
        """返回三个空格的分隔符。"""
        provider = make_provider()
        self.assertEqual(provider.get_break_string(), "   ")

    # --- __init__ defaults ---

    def test_init_sets_defaults(self):
        """未设置 model_name/voice_name/output_format 时使用默认值。"""
        config = make_config()
        with patch("openai.OpenAI"):
            provider = MiMoTTSProvider(config)
        self.assertEqual(config.model_name, "mimo-v2.5-tts")
        self.assertEqual(config.voice_name, "mimo_default")
        self.assertEqual(config.output_format, "mp3")

    def test_init_preserves_existing_values(self):
        """已设置的 config 值不应被覆盖。"""
        config = make_config(model_name="custom-model", voice_name="Mia", output_format="wav")
        with patch("openai.OpenAI"):
            provider = MiMoTTSProvider(config)
        self.assertEqual(config.model_name, "custom-model")
        self.assertEqual(config.voice_name, "Mia")
        self.assertEqual(config.output_format, "wav")

    def test_init_style_from_config(self):
        """mimo_style 通过 config 传递给 self.style。"""
        config = make_config(mimo_style="东北话")
        with patch("openai.OpenAI"):
            provider = MiMoTTSProvider(config)
        self.assertEqual(provider.style, "东北话")


class TestMiMoHelpers(unittest.TestCase):
    """模块级辅助函数测试。"""

    def test_get_mimo_supported_voices(self):
        """返回预期的音色列表。"""
        voices = get_mimo_supported_voices()
        self.assertIsInstance(voices, list)
        self.assertEqual(len(voices), 9)
        self.assertIn("mimo_default", voices)
        self.assertIn("冰糖", voices)
        self.assertIn("茉莉", voices)
        self.assertIn("苏打", voices)
        self.assertIn("白桦", voices)
        self.assertIn("Mia", voices)
        self.assertIn("Chloe", voices)
        self.assertIn("Milo", voices)
        self.assertIn("Dean", voices)

    def test_get_mimo_supported_voices_matches_constant(self):
        """辅助函数返回值与 MIMO_VOICES 常量一致。"""
        self.assertEqual(get_mimo_supported_voices(), MIMO_VOICES)

    def test_get_mimo_supported_output_formats(self):
        """返回预期的格式列表。"""
        formats = get_mimo_supported_output_formats()
        self.assertIsInstance(formats, list)
        self.assertEqual(len(formats), 4)
        self.assertIn("wav", formats)
        self.assertIn("mp3", formats)
        self.assertIn("pcm", formats)
        self.assertIn("pcm16", formats)

    def test_get_mimo_supported_output_formats_matches_constant(self):
        """辅助函数返回值与 MIMO_OUTPUT_FORMATS 常量一致。"""
        self.assertEqual(get_mimo_supported_output_formats(), MIMO_OUTPUT_FORMATS)


if __name__ == "__main__":
    unittest.main()
