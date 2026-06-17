import json
import os
import re
from typing import Any

import httpx

from models.schemas import StyleDNA


class StyleExtractor:
    """使用 OpenAI 兼容视觉接口提取风格 DNA，失败时回退到本地启发式解析。"""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = (base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.model = model or os.getenv("VISION_MODEL") or "gpt-4o"

    async def analyze(
        self,
        *,
        style_name: str,
        palette: list[str],
        image_url: str | None = None,
        image_base64: str | None = None,
        description: str | None = None,
    ) -> tuple[StyleDNA, str]:
        if self.api_key and (image_url or image_base64):
            try:
                return await self._analyze_with_llm(
                    style_name=style_name,
                    palette=palette,
                    image_url=image_url,
                    image_base64=image_base64,
                    description=description,
                )
            except Exception:
                # 视觉接口不可用时不要阻断本地 demo 和测试流程。
                pass

        return self._fallback_analysis(description or style_name, palette)

    async def _analyze_with_llm(
        self,
        *,
        style_name: str,
        palette: list[str],
        image_url: str | None,
        image_base64: str | None,
        description: str | None,
    ) -> tuple[StyleDNA, str]:
        image_content = image_url or self._normalize_image_base64(image_base64)
        prompt = (
            "你是 AI 视频美术风格分析器。请根据参考图和描述输出 JSON，字段必须包含 "
            "color_temperature, saturation_level, contrast_ratio, lighting_style, shadow_style, "
            "texture_quality, line_art, rendering_engine, atmosphere_particles, artistic_keywords, "
            "negative_style_lock, reference_prompt。不要输出 markdown。"
            f"\n风格名: {style_name}\n用户描述: {description or '无'}\n已提取主色: {', '.join(palette)}"
        )
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_content}},
                    ],
                }
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]

        parsed = json.loads(content)
        reference_prompt = parsed.pop("reference_prompt", "")
        parsed["color_palette"] = palette
        dna = StyleDNA(**parsed)
        return dna, reference_prompt or self.build_reference_prompt(dna)

    def _fallback_analysis(self, text: str, palette: list[str]) -> tuple[StyleDNA, str]:
        normalized = text.lower()
        keywords = self._extract_keywords(text)
        color_temperature = "偏冷" if self._contains_any(normalized, ["冷", "蓝", "青", "cool"]) else "偏暖"
        if self._contains_any(normalized, ["中性", "neutral", "灰"]):
            color_temperature = "中性"

        dna = StyleDNA(
            color_palette=palette,
            color_temperature=color_temperature,
            saturation_level="中高饱和" if self._contains_any(normalized, ["高饱和", "霓虹", "vivid"]) else "中等饱和",
            contrast_ratio="高对比" if self._contains_any(normalized, ["高对比", "强对比", "contrast"]) else "中对比",
            lighting_style=self._pick_lighting(text),
            shadow_style="硬边阴影，层次清晰" if self._contains_any(normalized, ["硬边", "强阴影", "hard shadow"]) else "柔和阴影，过渡自然",
            texture_quality=self._pick_texture(text),
            line_art="细描边" if self._contains_any(normalized, ["描边", "线稿", "line"]) else "无描边",
            rendering_engine=self._pick_engine(text),
            atmosphere_particles=self._pick_particles(text),
            artistic_keywords=keywords,
            negative_style_lock=["写实摄影风格", "3D塑料感", "低质量", "模糊", "风格漂移"],
        )
        return dna, self.build_reference_prompt(dna)

    def build_reference_prompt(self, dna: StyleDNA) -> str:
        parts = [
            "masterpiece",
            "best quality",
            dna.rendering_engine,
            dna.texture_quality,
            dna.lighting_style,
            dna.shadow_style,
            dna.color_temperature,
            dna.saturation_level,
            dna.contrast_ratio,
            *dna.artistic_keywords,
            "ultra detailed",
        ]
        return ", ".join(dict.fromkeys(part for part in parts if part))

    def _extract_keywords(self, text: str) -> list[str]:
        candidates = [
            "新国漫",
            "水墨渲染",
            "三渲二",
            "电影级光影",
            "8K",
            "细腻皮肤纹理",
            "霓虹",
            "赛博朋克",
            "未来感",
            "国风",
            "写意",
        ]
        found = [keyword for keyword in candidates if keyword.lower() in text.lower()]
        extra = [part.strip() for part in re.split(r"[,，、\s]+", text) if 2 <= len(part.strip()) <= 12]
        return list(dict.fromkeys(found + extra))[:10] or ["电影级光影", "统一美术风格", "高质量渲染"]

    def _pick_lighting(self, text: str) -> str:
        if self._contains_any(text.lower(), ["侧逆光", "轮廓光", "rim"]):
            return "侧逆光+轮廓光"
        if self._contains_any(text.lower(), ["霓虹", "neon"]):
            return "霓虹边缘光"
        return "电影级柔和主光"

    def _pick_texture(self, text: str) -> str:
        if self._contains_any(text.lower(), ["三渲二", "2.5d", "toon"]):
            return "2.5D三渲二，皮肤半写实，材质细腻"
        if self._contains_any(text.lower(), ["水墨", "ink"]):
            return "水墨晕染纹理，纸面颗粒感"
        return "高精度数字绘制，细腻材质纹理"

    def _pick_engine(self, text: str) -> str:
        if self._contains_any(text.lower(), ["unreal", "ue"]):
            return "Unreal Engine风格"
        if self._contains_any(text.lower(), ["水墨", "国漫", "三渲二"]):
            return "新国漫三渲二渲染"
        return "电影级数字渲染"

    def _pick_particles(self, text: str) -> list[str]:
        particles = []
        if self._contains_any(text.lower(), ["樱花", "花瓣"]):
            particles.append("飘落的花瓣")
        if self._contains_any(text.lower(), ["灰尘", "微粒", "粒子"]):
            particles.append("细微空气粒子")
        if self._contains_any(text.lower(), ["霓虹", "赛博"]):
            particles.append("霓虹光雾")
        return particles or ["轻微空气微粒"]

    @staticmethod
    def _contains_any(text: str, needles: list[str]) -> bool:
        return any(needle.lower() in text for needle in needles)

    @staticmethod
    def _normalize_image_base64(image_base64: str | None) -> str | None:
        if not image_base64:
            return None
        if image_base64.startswith("data:image"):
            return image_base64
        return f"data:image/png;base64,{image_base64}"
