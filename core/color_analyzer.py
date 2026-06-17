import base64
import io
import math
from pathlib import Path

import httpx
from colorthief import ColorThief
from PIL import Image


class ColorAnalyzer:
    """负责图片主色调提取和调色板相似度计算。"""

    fallback_palette = ["#1f2937", "#2563eb", "#f8fafc", "#ef4444"]

    def extract_palette_from_bytes(self, image_bytes: bytes, color_count: int = 5) -> list[str]:
        if not image_bytes:
            return self.fallback_palette.copy()

        try:
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            buffer.seek(0)
            palette = ColorThief(buffer).get_palette(color_count=color_count, quality=1)
            return [self.rgb_to_hex(color) for color in palette]
        except Exception:
            return self.fallback_palette.copy()

    async def extract_palette_from_url(self, image_url: str, color_count: int = 5) -> list[str]:
        image_bytes = await self.load_image_bytes(image_url)
        return self.extract_palette_from_bytes(image_bytes, color_count=color_count)

    async def extract_palette(
        self,
        image_url: str | None = None,
        image_base64: str | None = None,
        color_count: int = 5,
    ) -> list[str]:
        if image_base64:
            return self.extract_palette_from_bytes(self.decode_image_base64(image_base64), color_count)
        if image_url:
            return await self.extract_palette_from_url(image_url, color_count)
        return self.fallback_palette.copy()

    async def load_image_bytes(self, image_url: str) -> bytes:
        if image_url.startswith(("http://", "https://")):
            async with httpx.AsyncClient(timeout=20) as client:
                response = await client.get(image_url)
                response.raise_for_status()
                return response.content

        path = Path(image_url)
        if path.exists():
            return path.read_bytes()

        if image_url.startswith("data:image"):
            return self.decode_image_base64(image_url)

        raise ValueError(f"无法读取图片: {image_url}")

    def decode_image_base64(self, value: str) -> bytes:
        payload = value.split(",", 1)[1] if "," in value else value
        return base64.b64decode(payload)

    def palette_similarity(self, palette_a: list[str], palette_b: list[str]) -> float:
        if not palette_a or not palette_b:
            return 0.0

        colors_a = [self.hex_to_rgb(color) for color in palette_a]
        colors_b = [self.hex_to_rgb(color) for color in palette_b]

        # 每个参考色匹配目标调色板中距离最近的颜色，适合调色板长度不同的情况。
        distances = []
        for color_a in colors_a:
            nearest = min(self.color_distance(color_a, color_b) for color_b in colors_b)
            distances.append(nearest)

        average_distance = sum(distances) / len(distances)
        max_distance = math.sqrt(255**2 * 3)
        score = 1 - (average_distance / max_distance)
        return round(max(0.0, min(1.0, score)), 4)

    @staticmethod
    def rgb_to_hex(color: tuple[int, int, int]) -> str:
        return "#{:02x}{:02x}{:02x}".format(*color)

    @staticmethod
    def hex_to_rgb(color: str) -> tuple[int, int, int]:
        normalized = color.strip().lstrip("#")
        if len(normalized) != 6:
            raise ValueError(f"非法 HEX 颜色: {color}")
        return tuple(int(normalized[index : index + 2], 16) for index in (0, 2, 4))

    @staticmethod
    def color_distance(color_a: tuple[int, int, int], color_b: tuple[int, int, int]) -> float:
        return math.sqrt(sum((channel_a - channel_b) ** 2 for channel_a, channel_b in zip(color_a, color_b)))
