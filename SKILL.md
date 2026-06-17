---
name: style-unification-controller
description: Use when creating, running, or extending an AI video style unification controller that extracts style DNA from reference images or descriptions, generates style-lock prompts for Jimeng, Keling, Runway, LiblibAI, and OiiOii, or checks image style consistency.
---

# Style Unification Controller

## Overview

Use this skill to work on the bundled FastAPI app for AI video style unification. The app accepts a reference image or style description, creates structured style DNA, renders platform-specific style-lock prompts, and checks style similarity between two images.

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and set `OPENAI_API_KEY` when real vision analysis is needed.
3. Start the app:
   ```bash
   uvicorn main:app --reload
   ```
4. Open `http://127.0.0.1:8000` for the single-page UI or `http://127.0.0.1:8000/docs` for API docs.

## Core Workflow

1. Extract style with `POST /api/style/extract` for JSON input or `POST /api/style/extract-upload` for image uploads.
2. Generate prompts with `GET /api/style/{style_id}/prompts`.
3. Check style consistency with `POST /api/style/check-consistency`.

## Project Map

- `main.py`: FastAPI routes and static frontend serving.
- `models/schemas.py`: Pydantic contracts for requests, responses, style DNA, and platform prompts.
- `services/style_service.py`: In-memory style store and business orchestration.
- `core/style_extractor.py`: OpenAI-compatible GPT-4V analysis with deterministic local fallback.
- `core/color_analyzer.py`: `colorthief` palette extraction and palette similarity.
- `core/prompt_generator.py`: Jinja2 rendering for five platform templates.
- `core/consistency_checker.py`: Style similarity scoring and prompt suggestions.
- `config/templates/*.j2`: One prompt template per platform.
- `static/index.html`: HTML/JS frontend with upload, preview, palette, tabs, and copy buttons.

## Development Notes

- Keep every platform prompt template independent so wording can evolve without touching Python code.
- Preserve the local fallback in `style_extractor.py`; the app must remain runnable without an API key.
- Store only short-lived demo data in memory. If persistence is needed, add SQLite behind `StyleService` without changing API models.
- Use Chinese comments for non-obvious implementation decisions.

## Verification

Run:

```bash
python -m pytest tests/test_style.py -q
python -m compileall .
```
