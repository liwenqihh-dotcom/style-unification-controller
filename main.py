import base64
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from models.schemas import (
    ConsistencyCheckRequest,
    ConsistencyResult,
    PlatformPrompt,
    StyleExtractionRequest,
    StyleProfile,
)
from services.style_service import StyleService


BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="StyleUnificationController", version="1.0.0")
style_service = StyleService()


@app.post("/api/style/extract", response_model=StyleProfile)
async def extract_style(request: StyleExtractionRequest) -> StyleProfile:
    return await style_service.extract_style(request)


@app.post("/api/style/extract-upload", response_model=StyleProfile)
async def extract_style_upload(
    file: Annotated[UploadFile, File()],
    style_name: Annotated[str, Form()] = "未命名风格",
    style_description: Annotated[str | None, Form()] = None,
) -> StyleProfile:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="请上传图片文件")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="图片内容为空")

    image_base64 = f"data:{file.content_type};base64,{base64.b64encode(image_bytes).decode('utf-8')}"
    request = StyleExtractionRequest(
        image_base64=image_base64,
        style_name=style_name,
        style_description=style_description,
    )
    return await style_service.extract_style(request)


@app.get("/api/style/{style_id}", response_model=StyleProfile)
async def get_style(style_id: str) -> StyleProfile:
    try:
        return style_service.get_style(style_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/style/{style_id}/prompts", response_model=list[PlatformPrompt])
async def get_platform_prompts(style_id: str) -> list[PlatformPrompt]:
    try:
        return await style_service.generate_platform_prompts(style_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/style/check-consistency", response_model=ConsistencyResult)
async def check_consistency(request: ConsistencyCheckRequest) -> ConsistencyResult:
    try:
        return await style_service.check_consistency(request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/", response_class=HTMLResponse)
async def root() -> HTMLResponse:
    return HTMLResponse((BASE_DIR / "static" / "index.html").read_text(encoding="utf-8"))


app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
