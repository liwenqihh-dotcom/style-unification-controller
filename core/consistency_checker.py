from core.color_analyzer import ColorAnalyzer
from models.schemas import ConsistencyResult, StyleProfile


class ConsistencyChecker:
    """根据调色板相似度评估目标图与参考风格的一致性。"""

    def __init__(self, color_analyzer: ColorAnalyzer | None = None) -> None:
        self.color_analyzer = color_analyzer or ColorAnalyzer()

    async def compare(
        self,
        style: StyleProfile,
        *,
        target_image_url: str | None = None,
        target_image_base64: str | None = None,
    ) -> ConsistencyResult:
        target_palette = await self.color_analyzer.extract_palette(
            image_url=target_image_url,
            image_base64=target_image_base64,
        )
        palette_score = self.color_analyzer.palette_similarity(style.visual_dna.color_palette, target_palette)
        score = round(palette_score, 2)

        mismatch_areas = self._mismatch_areas(score)
        suggestion = self._suggestion(style, score)
        return ConsistencyResult(
            consistency_score=score,
            mismatch_areas=mismatch_areas,
            suggestion=suggestion,
            details={
                "reference_palette": style.visual_dna.color_palette,
                "target_palette": target_palette,
                "palette_similarity": palette_score,
            },
        )

    def _mismatch_areas(self, score: float) -> list[str]:
        if score >= 0.86:
            return []
        if score >= 0.65:
            return ["主色调存在轻微偏移", "局部饱和度可能不稳定"]
        return ["主色调偏差明显", "整体色彩温度不一致", "风格锁定强度不足"]

    def _suggestion(self, style: StyleProfile, score: float) -> str:
        palette_text = "、".join(style.visual_dna.color_palette[:3])
        if score >= 0.86:
            return "风格一致性较高，可继续沿用当前 Prompt。"
        return (
            f"在 Prompt 中强化 {style.visual_dna.color_temperature}、"
            f"{style.visual_dna.shadow_style}，并显式锁定主色调 {palette_text}。"
        )
