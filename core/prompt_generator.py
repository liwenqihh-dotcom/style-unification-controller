import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from models.schemas import PlatformPrompt, PlatformType, StyleProfile


class PromptGenerator:
    """按平台模板生成可复制的风格锁定 Prompt。"""

    def __init__(self, config_dir: Path | None = None) -> None:
        self.config_dir = config_dir or Path(__file__).resolve().parents[1] / "config"
        self.templates_dir = self.config_dir / "templates"
        self.env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=select_autoescape(default=False),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.platform_config = self._load_platform_config()

    def generate_all(self, style: StyleProfile) -> list[PlatformPrompt]:
        return [self.generate(style, platform) for platform in PlatformType]

    def generate(self, style: StyleProfile, platform: PlatformType) -> PlatformPrompt:
        template = self.env.get_template(f"{platform.value}.j2")
        rendered = template.render(style=style, style_name=style.style_name, visual_dna=style.visual_dna).strip()
        config = self.platform_config[platform.value]
        negative = "，".join(style.visual_dna.negative_style_lock + config["extra_negative"])

        return PlatformPrompt(
            platform=platform,
            platform_name=config["platform_name"],
            positive_prompt=rendered,
            negative_prompt=negative,
            parameter_suggestion=config["parameter_suggestion"],
            aspect_ratio=config["aspect_ratio"],
            duration=config["duration"],
        )

    def _load_platform_config(self) -> dict:
        config_path = self.config_dir / "platforms.json"
        return json.loads(config_path.read_text(encoding="utf-8"))
