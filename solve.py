"""Entry point CLI para consultar a imagem no overlay minimalista."""

from __future__ import annotations

import sys
from pathlib import Path

from config import load_config, load_env
from ui import show_overlay


def main() -> int:
    cfg = load_config()
    env = load_env()

    if len(sys.argv) == 2 and sys.argv[1] == "--check":
        has_gemini = bool(env.get("GEMINI_API_KEY"))
        has_or = bool(env.get("OPENROUTER_API_KEY"))
        print(
            f"Provedor: {cfg.provider} | Modo: {cfg.mode} | Stealth: {cfg.stealth_mode} | "
            f"Gemini: {'OK' if has_gemini else 'sem chave'} | "
            f"OpenRouter: {'OK' if has_or else 'sem chave'}"
        )
        return 0 if (has_gemini or has_or or cfg.provider == "ollama") else 1

    if len(sys.argv) == 2 and sys.argv[1] == "--test-ui":
        sample = (
            "Alternativa correta: B\n\n"
            "Pela segunda lei de Newton (**F = m · a**), a força resultante é "
            "proporcional à aceleração `a = F / m`."
        )
        show_overlay(image_path=None, initial_text=sample, auto_close_ms=500)
        return 0

    if len(sys.argv) < 2:
        print("Uso: python solve.py <caminho_da_imagem>")
        return 1

    image_path = Path(sys.argv[1])
    if not image_path.exists():
        show_overlay(initial_text=f"Imagem não encontrada:\n{image_path}")
        return 1

    show_overlay(image_path=image_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
