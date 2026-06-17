import asyncio
import base64
import io
import sys
from pathlib import Path

from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


def make_image_bytes(color: tuple[int, int, int]) -> bytes:
    image = Image.new("RGB", (32, 32), color)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def make_data_url(color: tuple[int, int, int]) -> str:
    encoded = base64.b64encode(make_image_bytes(color)).decode("utf-8")
    return f"data:image/png;base64,{encoded}"


def test_description_extraction_generates_five_platform_prompts():
    from models.schemas import StyleExtractionRequest
    from services.style_service import StyleService

    service = StyleService()
    profile = asyncio.run(
        service.extract_style(
            StyleExtractionRequest(
                style_name="新国漫水墨",
                style_description="冷色调，新国漫水墨渲染，电影级侧逆光，高对比，细腻皮肤纹理",
            )
        )
    )

    prompts = asyncio.run(service.generate_platform_prompts(profile.style_id))

    assert profile.style_id.startswith("style_")
    assert profile.visual_dna.color_palette
    assert len(prompts) == 5
    assert {prompt.platform.value for prompt in prompts} == {
        "jimeng",
        "keling",
        "runway",
        "liblibai",
        "oiioii",
    }
    assert all(prompt.positive_prompt for prompt in prompts)
    assert all(prompt.negative_prompt for prompt in prompts)
    assert all(prompt.duration for prompt in prompts)


def test_color_similarity_scores_matching_palettes_higher_than_different_palettes():
    from core.color_analyzer import ColorAnalyzer

    analyzer = ColorAnalyzer()
    red_palette = analyzer.extract_palette_from_bytes(make_image_bytes((220, 20, 60)))
    red_palette_again = analyzer.extract_palette_from_bytes(make_image_bytes((210, 30, 70)))
    blue_palette = analyzer.extract_palette_from_bytes(make_image_bytes((20, 70, 220)))

    close_score = analyzer.palette_similarity(red_palette, red_palette_again)
    distant_score = analyzer.palette_similarity(red_palette, blue_palette)

    assert close_score > 0.85
    assert distant_score < close_score


def test_consistency_checker_accepts_uploaded_target_image():
    from models.schemas import ConsistencyCheckRequest, StyleExtractionRequest
    from services.style_service import StyleService

    service = StyleService()
    profile = asyncio.run(
        service.extract_style(
            StyleExtractionRequest(
                style_name="红色霓虹",
                image_base64=make_data_url((220, 20, 60)),
                style_description="高饱和红色霓虹，硬边阴影，未来感材质",
            )
        )
    )

    result = asyncio.run(
        service.check_consistency(
            ConsistencyCheckRequest(
                reference_style_id=profile.style_id,
                target_image_base64=make_data_url((210, 30, 70)),
            )
        )
    )

    assert result.consistency_score > 0.8
    assert isinstance(result.mismatch_areas, list)
    assert result.suggestion


def test_api_upload_extract_and_prompt_flow():
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)
    response = client.post(
        "/api/style/extract-upload",
        data={
            "style_name": "上传参考图风格",
            "style_description": "三渲二，冷暖对比，轮廓光，微粒氛围",
        },
        files={"file": ("reference.png", make_image_bytes((24, 48, 96)), "image/png")},
    )

    assert response.status_code == 200
    style_id = response.json()["style_id"]

    prompts_response = client.get(f"/api/style/{style_id}/prompts")

    assert prompts_response.status_code == 200
    assert len(prompts_response.json()) == 5
