from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator


class PlatformType(str, Enum):
    JIMENG = "jimeng"
    KELING = "keling"
    RUNWAY = "runway"
    LIBLIBAI = "liblibai"
    OIIOII = "oiioii"


class StyleDNA(BaseModel):
    color_palette: list[str] = Field(default_factory=list, description="主色调HEX值列表")
    color_temperature: str = "中性"
    saturation_level: str = "中等饱和"
    contrast_ratio: str = "中对比"
    lighting_style: str = "柔和主光"
    shadow_style: str = "自然阴影"
    texture_quality: str = "细腻纹理"
    line_art: str = "无描边"
    rendering_engine: str = "电影级数字渲染"
    atmosphere_particles: list[str] = Field(default_factory=list)
    artistic_keywords: list[str] = Field(default_factory=list)
    negative_style_lock: list[str] = Field(default_factory=list)


class StyleProfile(BaseModel):
    style_id: str
    style_name: str
    visual_dna: StyleDNA
    reference_prompt: str
    created_at: str


class PlatformPrompt(BaseModel):
    platform: PlatformType
    platform_name: str
    positive_prompt: str
    negative_prompt: str
    parameter_suggestion: dict[str, str]
    aspect_ratio: str = "16:9"
    duration: str = "5s"


class StyleExtractionRequest(BaseModel):
    image_url: str | None = None
    image_base64: str | None = None
    style_description: str | None = None
    style_name: str = "未命名风格"

    @model_validator(mode="after")
    def require_input(self) -> "StyleExtractionRequest":
        if not any([self.image_url, self.image_base64, self.style_description]):
            raise ValueError("请至少提供参考图 URL、base64 图片或风格描述")
        return self


class ConsistencyCheckRequest(BaseModel):
    reference_style_id: str
    target_image_url: str | None = None
    target_image_base64: str | None = None

    @model_validator(mode="after")
    def require_target(self) -> "ConsistencyCheckRequest":
        if not any([self.target_image_url, self.target_image_base64]):
            raise ValueError("请提供目标图片 URL 或 base64 图片")
        return self


class ConsistencyResult(BaseModel):
    consistency_score: float
    mismatch_areas: list[str]
    suggestion: str
    details: dict[str, Any] = Field(default_factory=dict)
