import uuid
from datetime import datetime

from core.color_analyzer import ColorAnalyzer
from core.consistency_checker import ConsistencyChecker
from core.prompt_generator import PromptGenerator
from core.style_extractor import StyleExtractor
from models.schemas import (
    ConsistencyCheckRequest,
    ConsistencyResult,
    PlatformPrompt,
    StyleExtractionRequest,
    StyleProfile,
)


class StyleService:
    """串联风格提取、Prompt 生成、内存存储和一致性检测。"""

    def __init__(
        self,
        extractor: StyleExtractor | None = None,
        prompt_generator: PromptGenerator | None = None,
        consistency_checker: ConsistencyChecker | None = None,
        color_analyzer: ColorAnalyzer | None = None,
    ) -> None:
        self.color_analyzer = color_analyzer or ColorAnalyzer()
        self.extractor = extractor or StyleExtractor()
        self.prompt_generator = prompt_generator or PromptGenerator()
        self.consistency_checker = consistency_checker or ConsistencyChecker(self.color_analyzer)
        self.styles_db: dict[str, StyleProfile] = {}

    async def extract_style(self, request: StyleExtractionRequest) -> StyleProfile:
        color_palette = await self.color_analyzer.extract_palette(
            image_url=request.image_url,
            image_base64=request.image_base64,
        )
        visual_dna, reference_prompt = await self.extractor.analyze(
            style_name=request.style_name,
            palette=color_palette,
            image_url=request.image_url,
            image_base64=request.image_base64,
            description=request.style_description,
        )

        style_id = f"style_{uuid.uuid4().hex[:8]}"
        profile = StyleProfile(
            style_id=style_id,
            style_name=request.style_name,
            visual_dna=visual_dna,
            reference_prompt=reference_prompt,
            created_at=datetime.now().isoformat(timespec="seconds"),
        )
        self.styles_db[style_id] = profile
        return profile

    async def generate_platform_prompts(self, style_id: str) -> list[PlatformPrompt]:
        style = self.get_style(style_id)
        return self.prompt_generator.generate_all(style)

    async def check_consistency(self, request: ConsistencyCheckRequest) -> ConsistencyResult:
        style = self.get_style(request.reference_style_id)
        return await self.consistency_checker.compare(
            style,
            target_image_url=request.target_image_url,
            target_image_base64=request.target_image_base64,
        )

    def get_style(self, style_id: str) -> StyleProfile:
        style = self.styles_db.get(style_id)
        if not style:
            raise KeyError(f"Style {style_id} not found")
        return style
