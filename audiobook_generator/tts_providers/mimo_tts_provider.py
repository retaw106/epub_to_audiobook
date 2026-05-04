"""MiMo-V2.5-TTS Provider — 使用 Chat Completions 格式调用。"""

import base64
import io
import logging
import os

from audiobook_generator.tts_providers.base_tts_provider import BaseTTSProvider
from audiobook_generator.utils.utils import split_text, set_audio_tags, merge_audio_segments

logger = logging.getLogger(__name__)

MIMO_BASE_URL = "https://token-plan-cn.xiaomimimo.com/v1"

MIMO_VOICES = [
    "mimo_default", "冰糖", "茉莉", "苏打", "白桦",
    "Mia", "Chloe", "Milo", "Dean",
]

MIMO_OUTPUT_FORMATS = ["wav", "mp3", "pcm", "pcm16"]


def get_mimo_supported_voices():
    return MIMO_VOICES


def get_mimo_supported_output_formats():
    return MIMO_OUTPUT_FORMATS


class MiMoTTSProvider(BaseTTSProvider):
    def __init__(self, config):
        config.model_name = config.model_name or "mimo-v2.5-tts"
        config.voice_name = config.voice_name or "mimo_default"
        config.output_format = config.output_format or "mp3"
        self.style = getattr(config, "mimo_style", None) or None
        super().__init__(config)

        from openai import OpenAI
        self.client = OpenAI(
            api_key=os.environ.get("MIMO_API_KEY"),
            base_url=os.environ.get("MIMO_BASE_URL", MIMO_BASE_URL),
            max_retries=3,
        )

    def text_to_speech(self, text, output_file, audio_tags):
        max_chars = 9668

        text_chunks = split_text(text, max_chars, self.config.language)

        audio_segments = []
        chunk_ids = []

        for i, chunk in enumerate(text_chunks, 1):
            chunk_id = f"chapter-{audio_tags.idx}_{audio_tags.title}_chunk_{i}_of_{len(text_chunks)}"
            logger.info(f"Processing {chunk_id}, length={len(chunk)}")
            logger.debug(f"Processing {chunk_id}, length={len(chunk)}, text=[{chunk}]")

            content = self._build_content(chunk)

            response = self.client.chat.completions.create(
                model=self.config.model_name,
                messages=[
                    {"role": "assistant", "content": content},
                ],
                extra_body={
                    "audio": {
                        "format": self.config.output_format,
                        "voice": self.config.voice_name,
                    }
                },
            )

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

    def _build_content(self, text):
        """拼接 style 前缀与待合成文本。"""
        if self.style:
            return f"<style>{self.style}</style>{text}"
        return text

    def get_break_string(self):
        return "   "

    def get_output_file_extension(self):
        return self.config.output_format

    def validate_config(self):
        if self.config.output_format not in MIMO_OUTPUT_FORMATS:
            raise ValueError(
                f"MiMo: 不支持的输出格式 '{self.config.output_format}'。"
                f"支持的格式: {MIMO_OUTPUT_FORMATS}"
            )
        if self.config.voice_name not in MIMO_VOICES:
            raise ValueError(
                f"MiMo: 不支持的音色 '{self.config.voice_name}'。"
                f"可用音色: {MIMO_VOICES}"
            )

    def estimate_cost(self, total_chars):
        return 0.0
