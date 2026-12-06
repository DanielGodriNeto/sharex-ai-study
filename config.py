"""Gerenciamento de configurações (config.json) e chaves de API (.env)."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
CONFIG_FILE = BASE_DIR / "config.json"

DEFAULT_CUSTOM_PROMPT = (
    "Responda em português de forma clara, objetiva e sem enrolação."
)

MODE_PROMPTS: dict[str, str] = {
    "direto": (
        "Analise a imagem enviada. Se houver alternativas (múltipla escolha ou V/F), "
        "comece a primeira linha EXATAMENTE com 'Alternativa correta: <letra/opção>'. "
        "Em seguida, dê uma justificativa curta em no máximo 2 linhas."
    ),
    "explicar": (
        "Analise a imagem enviada. Se houver alternativas, comece a primeira linha "
        "EXATAMENTE com 'Alternativa correta: <letra/opção>'. "
        "Depois explique o raciocínio passo a passo de forma didática."
    ),
    "traduzir": (
        "Traduza todo o texto relevante da imagem para português natural e, "
        "ao final, faça um resumo em 2 tópicos curtos."
    ),
}


@dataclass
class AppConfig:
    provider: str = "gemini"  # gemini | openrouter | ollama
    gemini_model: str = "gemini-3.5-flash-lite"
    openrouter_model: str = "google/gemini-2.5-flash"
    ollama_model: str = "llava"
    ollama_url: str = "http://localhost:11434"
    mode: str = "direto"
    custom_prompt: str = DEFAULT_CUSTOM_PROMPT
    stealth_mode: bool = False
    opacity: float = 0.88
    window_x: int | None = None
    window_y: int | None = None


def load_env() -> dict[str, str]:
    """Lê variáveis do arquivo .env (com suporte a UTF-8 BOM) e os.environ."""
    values: dict[str, str] = {}
    if ENV_FILE.exists():
        for raw in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip().strip('"').strip("'")

    for key in ("GEMINI_API_KEY", "GEMINI_MODEL", "OPENROUTER_API_KEY", "OLLAMA_URL"):
        if key not in values and key in os.environ:
            values[key] = os.environ[key]
    return values


def load_config() -> AppConfig:
    """Carrega AppConfig do config.json mesclando padrões."""
    cfg = AppConfig()
    env = load_env()
    if env.get("GEMINI_MODEL"):
        cfg.gemini_model = env["GEMINI_MODEL"]
    if env.get("OLLAMA_URL"):
        cfg.ollama_url = env["OLLAMA_URL"]

    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding="utf-8-sig"))
            for field_name in asdict(cfg):
                if field_name in data:
                    setattr(cfg, field_name, data[field_name])
        except Exception:
            pass
    return cfg


def save_config(cfg: AppConfig) -> None:
    """Salva AppConfig em config.json."""
    CONFIG_FILE.write_text(
        json.dumps(asdict(cfg), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def build_prompt(cfg: AppConfig, mode: str | None = None) -> str:
    """Combina o prompt do modo ativo com as instruções personalizadas do usuário."""
    active_mode = mode or cfg.mode
    base = MODE_PROMPTS.get(active_mode, MODE_PROMPTS["direto"])
    custom = cfg.custom_prompt.strip()
    if custom:
        return f"{base}\n\nInstruções adicionais do usuário:\n{custom}"
    return base
