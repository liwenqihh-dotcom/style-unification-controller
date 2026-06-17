# Style Unification Controller

AI 视频风格统一控制器。它可以从参考图或风格描述中提取一份可复用的 `Style DNA`，再为即梦、可灵、Runway、LiblibAI、OiiOii 生成风格锁定 Prompt，并对目标图片做风格一致性检测。

![Style Unification Controller workflow](assets/style-unification-workflow.svg)

## 核心能力

- 风格 DNA 提取：分析主色调、色温、饱和度、对比度、光影、阴影、材质、描边、渲染引擎和氛围粒子。
- 本地兜底可运行：未配置 `OPENAI_API_KEY` 时，也能根据风格描述和色彩分析生成可用的风格档案。
- 五平台 Prompt 适配：内置即梦、可灵、Runway、LiblibAI、OiiOii 的 Jinja2 模板。
- 风格一致性检测：比较参考风格与目标图片色卡，输出一致性分数、偏差点和修正建议。
- 单页 Web UI：支持上传参考图、输入风格描述、查看色卡、切换平台 Tab 和复制 Prompt。
- Codex Skill 友好：内置 `SKILL.md` 与 `agents/openai.yaml`，可作为本地技能包使用。

## 适用场景

- AI 漫剧、短剧、广告片需要跨镜头保持统一画风。
- 多平台生产时，需要把同一套风格约束翻译成不同平台的 Prompt。
- 需要根据参考图提炼“色彩、光影、材质、渲染方式”等可复制的风格规范。
- 批量生成视频前，需要检查新画面是否偏离既定美术风格。

## 快速开始

```bash
git clone https://github.com/liwenqihh-dotcom/style-unification-controller.git
cd style-unification-controller
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

启动服务：

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

打开：

```text
http://127.0.0.1:8000
```

API 文档：

```text
http://127.0.0.1:8000/docs
```

## API Key 配置

不配置 API Key 也能运行，本地启发式逻辑会接管风格分析。若需要真实视觉模型分析参考图，在 `.env` 中配置：

```bash
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
VISION_MODEL=gpt-4o
```

`OPENAI_BASE_URL` 支持 OpenAI-compatible 接口。

## API 用法

### 1. 提取风格 DNA

```bash
curl -s http://127.0.0.1:8000/api/style/extract \
  -H 'Content-Type: application/json' \
  -d '{
    "style_name": "新国漫水墨渲染",
    "style_description": "冷色调，新国漫水墨渲染，电影级侧逆光，高对比，细腻皮肤纹理"
  }'
```

也可以传入 `image_url` 或 `image_base64`：

```json
{
  "style_name": "赛博霓虹",
  "image_url": "https://example.com/reference.png",
  "style_description": "高饱和霓虹，硬边阴影，未来感材质"
}
```

返回的核心字段：

- `style_id`: 后续获取 Prompt 和做一致性检测的风格 ID。
- `visual_dna`: 结构化风格 DNA。
- `reference_prompt`: 可作为全局风格锚点的参考 Prompt。

### 2. 上传图片提取风格 DNA

```bash
curl -s http://127.0.0.1:8000/api/style/extract-upload \
  -F "file=@reference.png" \
  -F "style_name=上传参考图风格" \
  -F "style_description=三渲二，冷暖对比，轮廓光，微粒氛围"
```

### 3. 获取平台 Prompt

```bash
curl -s http://127.0.0.1:8000/api/style/style_ab12cd34/prompts
```

每个平台返回：

- `positive_prompt`
- `negative_prompt`
- `parameter_suggestion`
- `aspect_ratio`
- `duration`

### 4. 检查风格一致性

```bash
curl -s http://127.0.0.1:8000/api/style/check-consistency \
  -H 'Content-Type: application/json' \
  -d '{
    "reference_style_id": "style_ab12cd34",
    "target_image_base64": "data:image/png;base64,..."
  }'
```

返回示例：

```json
{
  "consistency_score": 0.87,
  "mismatch_areas": ["主色调存在轻微偏移"],
  "suggestion": "在 Prompt 中强化偏冷、硬边阴影，并显式锁定主色调 #1f2937、#2563eb、#f8fafc。",
  "details": {
    "reference_palette": ["#1f2937", "#2563eb"],
    "target_palette": ["#24314a", "#2b6ce8"],
    "palette_similarity": 0.87
  }
}
```

## 平台模板

模板位于 `config/templates/`：

| 平台 | 模板 | 适配重点 |
| --- | --- | --- |
| 即梦 | `jimeng.j2` | 中文自然描述、画风锁定、镜头与质感统一 |
| 可灵 | `keling.j2` | 动态连贯、材质与光影方向一致 |
| Runway | `runway.j2` | 英文 cinematic 表达、摄影语言与质感控制 |
| LiblibAI | `liblibai.j2` | SD 权重语法、LoRA/采样参数建议 |
| OiiOii | `oiioii.j2` | 竖屏短视频、色彩鲜艳度与风格化强度 |

平台默认参数在 `config/platforms.json` 中维护。

## 项目结构

```text
.
├── SKILL.md
├── agents/openai.yaml
├── config/
│   ├── platforms.json
│   └── templates/
├── core/
│   ├── color_analyzer.py
│   ├── consistency_checker.py
│   ├── prompt_generator.py
│   └── style_extractor.py
├── models/schemas.py
├── services/style_service.py
├── static/index.html
├── main.py
├── requirements.txt
└── tests/test_style.py
```

## 运行测试

```bash
python -m pytest tests/test_style.py -q
python -m compileall .
```

## 作为 Codex Skill 使用

安装为 Codex Skill 后，可以用类似提示触发：

```text
Use $style-unification-controller to extract style DNA from this reference image and generate style-lock prompts for Jimeng and Kling.
```

## 设计原则

- 风格先结构化，再模板化输出，避免每个平台 Prompt 各写各的。
- API Key 可选，保证 Demo、测试和本地工作流不被外部服务阻断。
- 平台模板独立维护，平台措辞变化不影响核心服务逻辑。
- 当前使用内存字典保存风格档案；如需生产持久化，可在 `StyleService` 后添加 SQLite 或其他存储。

## License

当前仓库尚未声明许可证。公开复用或二次分发前建议补充 `LICENSE`。
